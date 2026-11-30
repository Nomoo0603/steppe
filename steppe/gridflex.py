"""Grid-interactive batch delivery: compute that steps aside for peak hours.

Stdlib-only scenario tools.
- The shed calendar is a rule (for example, winter evenings), not grid-operator
  dispatch data.
- Fleet workloads are synthetic and labelled as such.
- `curtailment_headroom` follows the curtailment-enabled headroom idea of
  Norris et al., "Rethinking Load Growth" (Duke Nicholas Institute, 2025). It
  says nothing about Mongolia until it is given a real hourly load and
  available-capacity series.
"""
import heapq
import math
import random
from datetime import datetime, timedelta


def calendar(year=2027, shed_months=(11, 12, 1, 2), shed_start=17, shed_end=22):
    """Hourly local-time availability for one year: True means compute may run."""
    if not 0 <= shed_start <= shed_end <= 24:
        raise ValueError('Invalid shed window')
    hours, t = [], datetime(year, 1, 1)
    while t.year == year:
        hours.append(not (t.month in shed_months and shed_start <= t.hour < shed_end))
        t += timedelta(hours=1)
    return hours


def run_job(wall_hours, submit_hour, deadline_hours, available, resume_overhead_hours=2 / 60):
    """Schedule one job needing `wall_hours` of uninterrupted GPU time.

    It runs whenever the calendar allows, pauses at a durable checkpoint in shed
    hours and pays `resume_overhead_hours` each time it resumes. Times are hours
    from the calendar start and the calendar wraps.
    """
    if wall_hours <= 0 or deadline_hours <= 0 or resume_overhead_hours < 0:
        raise ValueError('Invalid job')
    t, remaining, segments, pauses, was_running = float(submit_hour), float(wall_hours), [], 0, None
    limit = submit_hour + 24 * 400
    while remaining > 1e-12:
        if t > limit:
            raise ValueError('Job cannot finish within the calendar horizon')
        hour = math.floor(t)
        end_of_hour = hour + 1.0
        if available[hour % len(available)]:
            if was_running is False:
                pauses += 1
                remaining += resume_overhead_hours
            step = min(remaining, end_of_hour - t)
            if segments and abs(segments[-1][1] - t) < 1e-9:
                segments[-1][1] = t + step
            else:
                segments.append([t, t + step])
            remaining -= step
            t += step
            was_running = True
        else:
            if was_running:
                was_running = False
            t = end_of_hour
    finish = t
    return {'submit': submit_hour, 'finish': finish, 'deadline': submit_hour + deadline_hours,
            'met': finish <= submit_hour + deadline_hours + 1e-9, 'pauses': pauses,
            'segments': [tuple(s) for s in segments], 'overhead_hours': pauses * resume_overhead_hours}


def synthetic_jobs(utilization, capacity_gpus, hours, seed=7, mean_gpu_hours=48.0, deadline_hours=24, max_gpus=8):
    """SYNTHETIC batch workload: uniform arrivals, exponential sizes capped so each job alone fits in half its deadline, offered load = utilization x capacity."""
    rng, jobs, offered = random.Random(seed), [], 0.0
    target = utilization * capacity_gpus * hours
    largest = max_gpus * deadline_hours / 2  # every job alone fits in half its deadline
    while offered < target:
        size = min(largest, max(1.0, rng.expovariate(1 / mean_gpu_hours)))
        jobs.append({'arrival': rng.randrange(hours), 'work': size, 'deadline': deadline_hours, 'max_gpus': max_gpus})
        offered += size
    jobs.sort(key=lambda j: j['arrival'])
    return jobs


def simulate_fleet(jobs, capacity_gpus, available, resume_overhead_hours=2 / 60):
    """Hourly earliest-deadline-first fluid schedule of batch jobs on a GPU fleet.

    A job uses at most max_gpus GPUs. It resumes from a durable checkpoint after
    any gap (shed hour or preemption) and pays resume_overhead_hours on each of
    its GPUs. A job finishing inside an hour is counted at the end of that hour,
    which is conservative.
    """
    year = len(available)
    unavailable_prefix = [0]
    for ok in available:
        unavailable_prefix.append(unavailable_prefix[-1] + (not ok))
    heap, served, nxt = [], 0.0, 0
    state = [{'remaining': j['work'], 'last': None, 'finish': None, 'pauses': 0} for j in jobs]
    overhead = 0.0
    t = 0
    horizon = year + 24 * 60
    while t < horizon and (nxt < len(jobs) or heap):
        while nxt < len(jobs) and jobs[nxt]['arrival'] <= t:
            heapq.heappush(heap, (jobs[nxt]['arrival'] + jobs[nxt]['deadline'], nxt))
            nxt += 1
        if available[t % year]:
            capacity, keep = float(capacity_gpus), []
            while heap and capacity > 1e-12:
                key, i = heapq.heappop(heap)
                s, j = state[i], jobs[i]
                if s['last'] is not None and s['last'] < t - 1:
                    s['pauses'] += 1
                    extra = resume_overhead_hours * j['max_gpus']
                    s['remaining'] += extra
                    overhead += extra
                take = min(s['remaining'], j['max_gpus'], capacity)
                s['remaining'] -= take
                capacity -= take
                served += take
                s['last'] = t
                if s['remaining'] <= 1e-9:
                    s['finish'] = t + 1
                else:
                    keep.append((key, i))
            for item in keep:
                heapq.heappush(heap, item)
        t += 1
    done = [s for s in state if s['finish'] is not None]
    on_time = sum(1 for s, j in zip(state, jobs) if s['finish'] is not None and s['finish'] <= j['arrival'] + j['deadline'])
    late = [s['finish'] - (j['arrival'] + j['deadline']) for s, j in zip(state, jobs) if s['finish'] is not None and s['finish'] > j['arrival'] + j['deadline']]
    work = sum(j['work'] for j in jobs)
    return {'jobs': len(jobs), 'completed': len(done), 'on_time_fraction': on_time / len(jobs),
            'mean_hours_late_when_late': sum(late) / len(late) if late else 0.0,
            'offered_utilization': work / (capacity_gpus * year),
            'available_hours': sum(available), 'shed_hours': year - sum(available),
            'overhead_fraction_of_work': overhead / work, 'resumes': sum(s['pauses'] for s in state)}


def curtailment_headroom(load_mw, capacity_mw, curtailed_fraction, tolerance_mw=0.1):
    """Largest constant new load (MW) whose curtailed energy stays within
    `curtailed_fraction` of its annual energy, given hourly system load and the
    available firm capacity. The new load is cut, partially or fully, in any hour
    where load plus new load would exceed capacity."""
    if len(load_mw) != len(capacity_mw) or not load_mw or not 0 <= curtailed_fraction < 1:
        raise ValueError('Need equal-length hourly series and a fraction in [0, 1)')

    def curtailed_share(added):
        if added <= 0:
            return 0.0
        cut = sum(min(added, max(0.0, l + added - c)) for l, c in zip(load_mw, capacity_mw))
        return cut / (added * len(load_mw))

    lo, hi = 0.0, max(capacity_mw) * 2 + 1
    if curtailed_share(tolerance_mw) > curtailed_fraction:
        return 0.0
    while hi - lo > tolerance_mw:
        mid = (lo + hi) / 2
        if curtailed_share(mid) <= curtailed_fraction:
            lo = mid
        else:
            hi = mid
    return lo

# STEPPE — Milestone 3 continuation: Remote execution and resource-efficient engineering

Continue from commit `8e9d28b` in the existing STEPPE repository.

Preserve the existing product direction, working engine, evaluation protocol and research artifacts.

## Critical development constraint

My development machine is an Apple M2 MacBook Air with only 8 GB unified memory.

The recent Docker build exhausted temporary disk space and caused serious memory pressure and temporary system unresponsiveness.

Do not repeat this approach.

Do not build large model-inclusive CUDA images locally, perform unnecessary x86-64 emulation, create duplicate model artifacts or run memory-intensive parallel jobs on my Mac.

Treat the laptop as a lightweight development and orchestration client.

Add these resource constraints to AGENTS.md.

## 1. Resolve the packaging blocker through simplicity

Question whether a custom model-inclusive Docker image is actually necessary.

Investigate current official Runpod documentation and existing deployment options, including:

- Prebuilt PyTorch/CUDA GPU Pod templates.
- Remote image builds.
- GitHub-based deployment.
- Separately stored, pinned model artifacts.
- Cached models or authorized artifact downloads.
- Lightweight worker packages.
- GitHub Actions or other appropriate remote build environments.

Official sources:

- https://docs.runpod.io/
- https://www.runpod.io/pricing
- https://docs.github.com/en/actions/
- https://docs.docker.com/desktop/settings-and-maintenance/settings/
- https://huggingface.co/docs/

Prefer the simplest approach that enables a genuine NVIDIA experiment without heavy local builds.

A suitable prebuilt GPU Pod with the STEPPE worker and exact model artifacts transferred separately may be preferable to a custom Serverless image for the initial validation.

If changing execution environments, update the comparison protocol accordingly. Do not claim that Pod-based experiments validate Serverless behavior.

Preserve model artifact hashes, exact revisions, inference settings, licensing and output-quality comparability.

Do not silently replace the shared FP16 model with a different checkpoint simply to simplify deployment.

## 2. Protect local resources

Before any substantial local operation:

- Check available disk space.
- Check available memory and memory pressure.
- Estimate temporary storage requirements.
- Avoid unnecessary duplicated files.
- Limit concurrency.
- Stop if resource usage risks destabilizing the host.

Do not delete user files, Docker volumes or important caches without authorization.

Perform lightweight unit tests and frontend development locally.

Offload heavy container builds and CUDA execution to an appropriate remote environment.

## 3. Establish private version control

The repository currently has no remote.

Prepare it for private GitHub hosting.

Inspect the repository for secrets, large model artifacts and inappropriate committed files.

Create appropriate ignore rules and artifact-management instructions.

Request my authorization to create and connect a private GitHub repository, or provide the exact steps necessary.

Investigate included GitHub Actions resources before depending on them. Verify current disk, memory, storage and billing limitations.

Do not assume a standard hosted runner can accommodate the previous 25 GB build.

## 4. Complete the NVIDIA experiment efficiently

Reuse the existing benchmark protocol and implementation.

Select the lowest-cost suitable execution environment based on verified current pricing and compatibility.

Prefer a short, disposable experiment over persistent infrastructure.

Preserve:

- Shared model and dataset integrity.
- Equivalent inference settings.
- Accurate timing boundaries.
- Quality acceptance checks.
- Durable recovery.
- Actual billing reconciliation.
- Verified cleanup.

Our existing proposed limits remain:

- Total experiment spending: $5, subject to explicit authorization.
- Maximum compute rate: $0.60/hour.
- No automatic top-ups.
- No unnecessary persistent storage.
- No unauthorized uploads or public publication.

The present spending authorization remains zero until I explicitly approve the experiment.

Account funding, artifact storage and transfer expenses must be disclosed separately.

If a simpler execution method changes the experimental comparison, explain what is preserved and what remains untested.

## 5. Preserve and strengthen our research

Retain the International Reference Baseline and FIBO One-GPU Pilot Proposal.

Update the research only when new experimental evidence exists.

The current 100-example, four-intent Banking77 result is an engineering validation, not proof of general commercial workload capability.

Prioritize obtaining a genuine independent GPU result before expanding model sizes, adding dashboards or developing additional infrastructure integrations.

## 6. Immediate deliverable

Complete all safe, zero-cost preparation.

Then provide a single consolidated setup request containing:

1. The recommended remote execution approach.
2. Why it is simpler than the previous image-build approach.
3. The exact GitHub and Runpod setup required from me.
4. Required credentials and permissions.
5. Expected funding and actual experiment costs.
6. The exact benchmark execution and cleanup procedure.
7. Remaining technical limitations.

Do not ask me to obtain a larger computer unless every reasonable remote execution alternative has been investigated.

Do not add unrelated features.

Follow Karpathy-inspired principles: think before coding, simplicity first, surgical changes and goal-driven execution.

We are building a compute delivery company. Our own engineering workflow should demonstrate that computation can be moved away from resource-constrained local machines onto appropriate external infrastructure.

Begin.

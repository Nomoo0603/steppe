"""Qwen2 eager attention with FP32 scores to prevent FP16 range overflow.

Based on Transformers4.57.1 modeling_qwen2.eager_attention_forward (Apache-2.0).
Only Q/K score computation is upcast. Weights, projections, probabilities and
values retain FP16; softmax already uses FP32 in the upstream implementation.
"""


def eager_fp32_scores(module, query, key, value, attention_mask, scaling, dropout=0.0, **kwargs):
    import torch
    from transformers.models.qwen2.modeling_qwen2 import repeat_kv
    key_states = repeat_kv(key, module.num_key_value_groups)
    value_states = repeat_kv(value, module.num_key_value_groups)
    scores = torch.matmul(query.float(), key_states.float().transpose(2, 3)) * scaling
    if attention_mask is not None:
        scores = scores + attention_mask[:, :, :, :key_states.shape[-2]].float()
    probabilities = torch.nn.functional.softmax(scores, dim=-1, dtype=torch.float32).to(query.dtype)
    probabilities = torch.nn.functional.dropout(probabilities, p=dropout, training=module.training)
    output = torch.matmul(probabilities, value_states).transpose(1, 2).contiguous()
    return output, probabilities

"""Authorized Linux NVIDIA worker. Explicit allowlist; no submitted code/URLs.
CUDA execution has NOT been validated in the Apple development environment.
"""
import os,re,time
MODEL_ID='Qwen/Qwen2.5-1.5B-Instruct'
PROMPT='Classify the request. Choose exactly one number. 1 = card_arrival: delivery of a new card has not arrived. 2 = cash_withdrawal_charge: a fee charged for withdrawing cash at an ATM. 3 = lost_or_stolen_card: a previously received physical card is lost or stolen. 4 = card_payment_wrong_exchange_rate: incorrect currency conversion exchange rate for a card payment. Reply with ONLY the number 1, 2, 3 or 4. Request: '
LABELS=['card_arrival','cash_withdrawal_charge','lost_or_stolen_card','card_payment_wrong_exchange_rate']
MODEL=None;TOKENIZER=None
def validate(data):
 if set(data)!= {'id','text'} or not isinstance(data['id'],str) or not 1<=len(data['id'])<=128 or not isinstance(data['text'],str) or len(data['text'])>10000: raise ValueError('Only bounded id/text inputs accepted')
 return data
def handler(job):
 global MODEL,TOKENIZER
 data=validate(job['input']);revision=os.environ.get('STEPPE_MODEL_REVISION','')
 if not re.fullmatch('[0-9a-f]{40}',revision): raise ValueError('Pin and verify upstream model commit before provisioning')
 import torch
 from transformers import AutoModelForCausalLM,AutoTokenizer
 if MODEL is None:
  TOKENIZER=AutoTokenizer.from_pretrained(MODEL_ID,revision=revision,trust_remote_code=False)
  MODEL=AutoModelForCausalLM.from_pretrained(MODEL_ID,revision=revision,trust_remote_code=False,torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32).to('cuda' if torch.cuda.is_available() else 'cpu').eval()
 prompt=TOKENIZER.apply_chat_template([{'role':'user','content':PROMPT+data['text']}],add_generation_prompt=True,tokenize=False)
 batch=TOKENIZER(prompt,return_tensors='pt').to(MODEL.device);start=time.perf_counter()
 with torch.inference_mode(): output=MODEL.generate(**batch,max_new_tokens=4,do_sample=False,pad_token_id=TOKENIZER.eos_token_id)
 generated=output[0][batch['input_ids'].shape[-1]:];raw=TOKENIZER.decode(generated,skip_special_tokens=True).strip()
 return {'id':data['id'],'label':LABELS[int(raw)-1] if raw in ('1','2','3','4') else None,'raw':raw,'input_tokens':batch['input_ids'].shape[-1],'output_tokens':len(generated),'seconds':time.perf_counter()-start,'model':MODEL_ID,'revision':revision,'precision':'float16 CUDA / float32 CPU; NOT same as local MLX 4-bit'}
if __name__=='__main__':
 import runpod
 runpod.serverless.start({'handler':handler})

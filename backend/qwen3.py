from pathlib import Path
import hashlib

FILE = Path(__file__).resolve().parents[1]/'models/Qwen3-4B-Q4_K_M.gguf'
SHA256 = '7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5'

def verify(path):
    with open(path,'rb') as stream:
        if hashlib.file_digest(stream,'sha256').hexdigest()!=SHA256:
            raise ValueError('Tệp mô hình không khớp Qwen3-4B Q4_K_M.')

def complete(model,prompt,limit=24,grammar=None):
    text=prompt.replace('<|','').replace('/think','')
    chat='<|im_start|>user\n'+text+'\n/no_think<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n'
    result=model.create_completion(prompt=chat,max_tokens=limit,temperature=0,
                                   grammar=grammar,stop=['<|im_end|>','<|im_start|>'])
    return result['choices'][0]['text'].strip()

def bridge(model,names):
    prompt=f"Film A cast: {names[0]}, {names[2]}. Film B cast: {names[2]}, {names[4]}. Which name appears in both lists? Output only the name."
    return complete(model,prompt)

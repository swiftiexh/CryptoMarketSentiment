from modelscope import snapshot_download

# 指定模型 ID
model_id = 'Qwen/Qwen3.5-9B'

# local_dir 指定下载到当前的哪个文件夹下
model_dir = snapshot_download(model_id, local_dir='/data/coding/qwen3.5-9B')

print(f"模型已下载至: {model_dir}")
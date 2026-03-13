import argparse
import json
import re
import time
from pathlib import Path

import pandas as pd
from openai import OpenAI
from tqdm import tqdm

# 初始化OpenAI客户端连接到SGLang服务
client = OpenAI(
    api_key="token-SGLang",
    base_url="http://localhost:8000/v1",
)

model_path = "/data/coding/qwen3.5-9B"


def analyze_sentiment(title, selftext):
    # 处理[removed]或[deleted]或空文本的情况
    if pd.isna(selftext) or str(selftext).strip() == "" or selftext == "[removed]" or selftext == "[deleted]":
        text_content = "" if pd.isna(title) else str(title)
    else:
        # 组合标题和内容，限制长度
        text_content = f"Title: {title}\n\nContent: {selftext}"
        if len(text_content) > 4096:
            text_content = text_content[:4096] + "..."

    # 构造提示词
    system_prompt = """You are a crypto sentiment analyst. Return only a valid JSON object with a single field: {\"score\": float from -1.0 to 1.0 with two decimals}. Consider sarcasm and irony: positive-sounding phrases during price crashes or concerning projects indicate negative sentiment. Base scores on evidence of actual gains or real developments. No text outside JSON."""

    user_prompt = f"""Analyze sentiment of this crypto post and return only JSON:

{text_content}

JSON output:"""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]

    try:
        response = client.chat.completions.create(
            model=model_path,
            messages=messages,
            max_tokens=100,
            temperature=0.1,
            top_p=0.9,
            extra_body={
                "top_k": 10,
                "chat_template_kwargs": {"enable_thinking": False},
            },
        )

        result_text = response.choices[0].message.content.strip()

        try:
            result = json.loads(result_text)
            score = float(result.get("score", 0.0))
            return max(-1.0, min(1.0, score))
        except json.JSONDecodeError:
            # 如果JSON解析失败，尝试从文本中提取
            score_match = re.search(r'"score"\s*:\s*(-?\d+\.?\d*)', result_text)
            if score_match:
                score = float(score_match.group(1))
                return max(-1.0, min(1.0, score))
            return 0.0

    except Exception as e:
        print(f"\n  警告: 处理出错 - {str(e)[:120]}")
        return 0.0


def process_csv(input_file, start_index=None):
    print(f"\n{'=' * 60}")
    print(f"开始处理文件: {input_file}")
    print(f"{'=' * 60}\n")

    df = pd.read_csv(input_file)
    total_records = len(df)
    print(f"总共 {total_records} 条记录\n")

    # 确保 score 列存在
    if "score" not in df.columns:
        df["score"] = None

    # 处理索引范围
    if start_index is not None:
        if start_index < 0 or start_index >= total_records:
            print(f"错误: start_index={start_index} 超出范围 [0, {total_records - 1}]")
            return
        to_process_idx = df.index[df.index >= start_index].tolist()
        print(f"从 index={start_index} 开始强制重跑，待处理 {len(to_process_idx)} 条（会覆盖已有结果）\n")
    else:
        # 默认只处理空值记录
        mask = df["score"].isna()
        to_process_idx = df[mask].index.tolist()
        if len(to_process_idx) == 0:
            print("所有记录已经完成情绪分析！")
            return
        print(f"发现 {len(to_process_idx)} 条记录还未分析\n")

    processed = 0
    errors = 0
    start_time = time.time()

    with tqdm(total=len(to_process_idx), desc="情绪分析进度") as pbar:
        for idx in to_process_idx:
            row = df.loc[idx]
            try:
                score = analyze_sentiment(row.get("title", ""), row.get("selftext", ""))
                df.at[idx, "score"] = score
                processed += 1

                # 每处理10条记录保存一次
                if processed % 10 == 0:
                    df.to_csv(input_file, index=False)
                    elapsed = time.time() - start_time
                    avg_time = elapsed / processed
                    remaining = (len(to_process_idx) - processed) * avg_time
                    pbar.set_postfix({
                        "已保存": processed,
                        "预计剩余": f"{remaining / 60:.1f}分钟",
                    })

                time.sleep(0.1)
            except Exception as e:
                print(f"\n处理第 {idx} 行时出错: {e}")
                df.at[idx, "score"] = 0.0
                errors += 1

            pbar.update(1)

    df.to_csv(input_file, index=False)

    print(f"\n{'=' * 60}")
    print("处理完成!")
    print(f"{'=' * 60}")
    print(f"成功处理: {processed} 条")
    print(f"出错记录: {errors} 条")
    print(f"总耗时: {(time.time() - start_time) / 60:.1f} 分钟")
    print(f"输出文件: {input_file}\n")


def main():
    parser = argparse.ArgumentParser(description="Crypto CSV sentiment analyzer")
    parser.add_argument("input_file", help="要处理的CSV文件路径")
    parser.add_argument(
        "--start-index",
        type=int,
        default=None,
        help="从该DataFrame索引开始强制重跑（会覆盖该索引及之后的score）",
    )
    args = parser.parse_args()

    if not Path(args.input_file).exists():
        print(f"错误: 文件不存在 - {args.input_file}")
        raise SystemExit(1)

    process_csv(args.input_file, start_index=args.start_index)


if __name__ == "__main__":
    main()

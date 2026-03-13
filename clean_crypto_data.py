import pandas as pd
from datetime import datetime
import os
from pathlib import Path

# 输入输出目录
data_dir = Path('data')

def process_time_field(row):
    # 优先级：created > retrieved > edited

    # 优先使用created时间
    time_value = None
    
    if pd.notna(row.get('created', None)) and row.get('created', 0) > 0:
        time_value = row['created']
    elif pd.notna(row.get('retrieved', None)) and row.get('retrieved', 0) > 0:
        time_value = row['retrieved']
    elif pd.notna(row.get('edited', None)) and row.get('edited', 0) > 0:
        time_value = row['edited']
    
    if time_value:
        # 将Unix时间戳转换为日期字符串
        try:
            date = datetime.fromtimestamp(time_value)
            return date.strftime('%Y-%m-%d')
        except:
            return None
    
    return None

def clean_data(input_file, output_file):
    print(f"\n处理文件: {input_file}")
    
    if not os.path.exists(input_file):
        print(f"  错误: 文件不存在 - {input_file}")
        return
    
    # 读取数据
    print("  读取数据...")
    df = pd.read_csv(input_file, low_memory=False)
    print(f"  原始数据: {len(df)} 条记录")
    
    # 处理时间字段
    print("  处理时间字段...")
    df['date'] = df.apply(process_time_field, axis=1)
    
    # 删除日期字段为空的记录
    df = df[df['date'].notna()]
    print(f"  删除无效日期记录后: {len(df)} 条记录")

    # 删除title为空的记录
    df = df[df['title'].notna()]
    df = df[df['title'].str.strip() != '']
    print(f"  删除空title记录后: {len(df)} 条记录")

    # 删除selftext为[removed]、[deleted]或空文本的记录
    df = df[df["selftext"].notna()]
    df = df[df["selftext"].str.strip() != ""]
    df = df[~df["selftext"].isin(["[removed]", "[deleted]"])]
    print(f"  删除无效selftext记录后: {len(df)} 条记录")

    # 保留 score 字段，记作 likes
    df['likes'] = df['score']
    print("  已将 score 字段重命名为 likes")
    
    # 只保留需要的字段
    print("  保留指定字段: submission, date, title, selftext, likes")
    cleaned_df = df[['submission', 'date', 'title', 'selftext', 'likes']].copy()
    
    # 保存清洗后的数据
    cleaned_df.to_csv(output_file, index=False)
    print(f"  已保存到: {output_file}")
    print(f"  最终记录数: {len(cleaned_df)}")
    
    # 输出一些统计信息
    print(f"  时间范围: {cleaned_df['date'].min()} 到 {cleaned_df['date'].max()}")
    print(f"  平均文本长度: {cleaned_df['selftext'].str.len().mean():.0f} 字符")
    
    return cleaned_df

def main():
    print("=" * 60)
    print("开始清洗加密货币Reddit数据")
    print("=" * 60)
    
    # 定义要处理的文件（从data文件夹读取，保存到data文件夹）
    files_to_process = [
        (data_dir / 'bitcoin_merged.csv', data_dir / 'bitcoin.csv'),
        (data_dir / 'ethereum_merged.csv', data_dir / 'ethereum.csv'),
        (data_dir / 'overall_merged.csv', data_dir / 'overall.csv')
    ]
    
    results = {}
    
    # 处理每个文件
    for input_file, output_file in files_to_process:
        result = clean_data(str(input_file), str(output_file))
        if result is not None:
            results[output_file] = result
    
    # 输出总结
    print("\n" + "=" * 60)
    print("清洗完成统计:")
    print("=" * 60)
    for output_file, df in results.items():
        print(f"{output_file}: {len(df)} 条有效记录")
    
    print("\n生成的文件:")
    for output_file in results.keys():
        print(f"  - {output_file}")

if __name__ == "__main__":
    main()

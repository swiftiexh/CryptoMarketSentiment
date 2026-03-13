import pandas as pd
import os
from pathlib import Path

# 定义三个类别及其对应的子文件夹
categories = {
    'bitcoin': ['bitcoin', 'btc', 'bitcoinbeginners', 'bitcoinmining'],
    'ethereum': ['ethtrader', 'ethereum', 'ethermining'],
    'overall': ['cryptocurrency', 'cryptomarkets', 'crypto_com', 
                'cryptocurrencytrading', 'loopringorg', 'binance', 
                'kucoin', 'coinbase', 'crypto_general']
}

# 基础路径
base_path = Path('Crypto Posts')
output_dir = Path('data')

# 创建输出目录（如果不存在）
output_dir.mkdir(exist_ok=True)

def merge_category_data(category_name, subreddits):
    print(f"\n正在处理 {category_name} 类别...")
    all_data = []
    
    for subreddit in subreddits:
        csv_path = base_path / subreddit / 'submission.csv'
        
        if not csv_path.exists():
            print(f"  警告: 文件不存在 - {csv_path}")
            continue
            
        try:
            # 读取CSV文件
            df = pd.read_csv(csv_path)
            print(f"  读取 {subreddit}: {len(df)} 条记录")
            all_data.append(df)
        except Exception as e:
            print(f"  错误: 读取 {csv_path} 失败 - {e}")
    
    if not all_data:
        print(f"  {category_name} 类别没有数据可以合并")
        return None
    
    # 合并所有数据
    merged_df = pd.concat(all_data, ignore_index=True)
    print(f"  合并完成: 总共 {len(merged_df)} 条记录")
    
    # 保存合并后的数据到data文件夹
    output_file = output_dir / f'{category_name}_merged.csv'
    merged_df.to_csv(output_file, index=False)
    print(f"  已保存到: {output_file}")
    
    return merged_df

def main():
    print("=" * 60)
    print("开始合并加密货币Reddit数据")
    print("=" * 60)
    
    # 检查基础路径是否存在
    if not base_path.exists():
        print(f"错误: 基础路径不存在 - {base_path}")
        return
    
    # 处理每个类别
    results = {}
    for category_name, subreddits in categories.items():
        result = merge_category_data(category_name, subreddits)
        if result is not None:
            results[category_name] = result
    
    # 输出统计信息
    print("\n" + "=" * 60)
    print("合并完成统计:")
    print("=" * 60)
    for category_name, df in results.items():
        print(f"{category_name}: {len(df)} 条记录")
    
    print("\n生成的文件:")
    for category_name in results.keys():
        print(f"  - data/{category_name}_merged.csv")

if __name__ == "__main__":
    main()

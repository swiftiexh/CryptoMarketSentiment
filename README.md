# 加密货币市场情绪分析

本项目用于构建 2022 年 Reddit 加密货币帖子数据的情绪指标，完整流程包括：

1. 下载本地模型（Qwen3.5-9B）
2. 启动 OpenAI 兼容推理服务（SGLang）
3. 合并多子版块原始数据
4. 清洗文本数据并保留关键字段
5. 逐帖情绪打分（`score`）
6. 按日聚合得到日度情绪指数（`date, score, sentiment_type`）

## 1. 项目说明

```
CryptoMarketSentiment
├── Crypto Posts/                        # 原始 Reddit 数据目录（分 subreddit）
│   └── ···
├── qwen3.5-9B/                          # 本地模型目录（下载后）
│   ├── ···
├── data/                                # 各阶段输出数据
│   ├── ···
├── download_model.py                    # 下载 Qwen3.5-9B 到本地目录
├── merge_crypto_data.py                 # 按三类主题合并 subreddit 数据
├── clean_crypto_data.py                 # 清洗字段、时间处理、过滤无效 selftext、保留 likes
├── sentiment_analysis.py                # 逐帖调用模型，写回 score（支持断点续跑）
├── calc_daily_sentiment.py              # 用 likes 加权聚合日度 score，并生成 sentiment_type
├── test.py                              # 单条请求联通性测试
└── README.md                            # 说明文档
```

## 2. 环境配置

建议 Python 3.10+。

安装依赖：

```bash
pip install pandas numpy tqdm openai modelscope
```

如果使用 SGLang，请按 CUDA/驱动环境安装对应版本。

## 3. 下载模型

执行：

```bash
python download_model.py
```

脚本会将 `Qwen/Qwen3.5-9B` 下载到：

```text
/data/coding/qwen3.5-9B
```

## 4. 启动推理服务（SGLang）

项目脚本使用 OpenAI 兼容接口：

- `base_url=http://localhost:8000/v1`
- `api_key=token-SGLang`（占位字符串）

参考如下方式启动：

```bash
python -m sglang.launch_server \
  --model-path /data/coding/qwen3.5-9B \
  --host 0.0.0.0 \
  --port 8000
```

先用单条测试验证服务是否正常：

```bash
python test.py
```

关键点：`test.py` 中已使用

```python
"chat_template_kwargs": {"enable_thinking": False}
```

该配置可避免输出冗长 `thinking process`，保证更稳定地产生结构化结果。

## 5. 合并原始数据

执行：

```bash
python merge_crypto_data.py
```

输出到 `data/`：

- `bitcoin_merged.csv`
- `ethereum_merged.csv`
- `overall_merged.csv`

> **数据分组规则**：`merge_crypto_data.py` 内置三类：
>
> 1. 比特币：`bitcoin`, `btc`, `bitcoinbeginners`, `bitcoinmining`
> 2. 以太坊：`ethtrader`, `ethereum`, `ethermining`
> 3. 整体市场：`cryptocurrency`, `cryptomarkets`, `crypto_com`, `cryptocurrencytrading`, `loopringorg`, `binance`, `kucoin`, `coinbase`, `crypto_general`

---

## 6. 数据清洗

执行：

```bash
python clean_crypto_data.py
```

清洗逻辑（当前版本）：

1. 时间字段合并：`created > retrieved > edited`，转 `YYYY-MM-DD`
2. 删除无效日期
3. 删除空 `title`
4. 删除无效 `selftext`：空值、空字符串、`[removed]`、`[deleted]`
5. 将原始 `score`（Reddit 分数）重命名为 `likes`
6. 最终保留字段：`submission`、`date`、`title`、`selftext`、`likes`

## 7. 逐帖情绪分析（score）

执行示例：

```bash
python sentiment_analysis.py data/bitcoin.csv
python sentiment_analysis.py data/ethereum.csv
python sentiment_analysis.py data/overall.csv
```

断点续跑（从指定索引覆盖重跑）：

```bash
python sentiment_analysis.py data/bitcoin.csv --start-index 16097
```

当前脚本行为：

- 仅写入 `score` 列（范围约束在 `[-1, 1]`）
- 每处理 10 条自动保存一次
- 无 `score` 时默认补列
- 默认仅处理 `score` 为空的行；指定 `--start-index` 时从该行向后强制覆盖

## 8. 计算日度情绪指数

执行示例：

```bash
python calc_daily_sentiment.py --input data/bitcoin.csv --output data/bitcoin_daily.csv
python calc_daily_sentiment.py --input data/ethereum.csv --output data/ethereum_daily.csv
python calc_daily_sentiment.py --input data/overall.csv --output data/overall_daily.csv
```

### 加权方法

以帖子点赞数 `likes` 作为影响力权重，使用平滑函数：

$$
weight_i = 1 + \log(1 + \max(likes_i, 0))
$$

日度分数：

$$
score_{day} = \frac{\sum_i score_i \cdot weight_i}{\sum_i weight_i}
$$

然后基于阈值生成日度 `sentiment_type`：

- `score > 0.05` -> `positive`
- `score < -0.05` -> `negative`
- 其余 -> `neutral`

输出字段：`date`、`score`、`sentiment_type`
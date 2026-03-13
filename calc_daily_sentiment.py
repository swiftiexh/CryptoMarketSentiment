import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def score_to_sentiment_type(score: float, neutral_band: float = 0.05) -> str:
    if score > neutral_band:
        return "positive"
    if score < -neutral_band:
        return "negative"
    return "neutral"


def compute_daily_sentiment(input_csv: Path, output_csv: Path, neutral_band: float = 0.05) -> None:
    df = pd.read_csv(input_csv)

    required_cols = {"date", "score", "likes"}
    missing = required_cols - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    df["date"] = pd.to_datetime(df["date"], errors="coerce").dt.strftime("%Y-%m-%d")
    df["score"] = pd.to_numeric(df["score"], errors="coerce")
    df["likes"] = pd.to_numeric(df["likes"], errors="coerce")

    df = df.dropna(subset=["date", "score", "likes"]).copy()

    # 加权方式: weight = 1 + log1p(max(likes, 0))
    likes_non_negative = df["likes"].clip(lower=0)
    df["weight"] = 1.0 + np.log1p(likes_non_negative)

    weighted_sum = (df["score"] * df["weight"]).groupby(df["date"]).sum()
    weight_sum = df["weight"].groupby(df["date"]).sum()
    daily_score = (weighted_sum / weight_sum).reset_index(name="score")

    daily = daily_score.sort_values("date").reset_index(drop=True)
    daily["sentiment_type"] = daily["score"].apply(lambda x: score_to_sentiment_type(float(x), neutral_band))
    daily = daily[["date", "score", "sentiment_type"]]

    output_csv.parent.mkdir(parents=True, exist_ok=True)
    daily.to_csv(output_csv, index=False)

    print(f"Input rows used: {len(df)}")
    print(f"Output daily rows: {len(daily)}")
    print(f"Saved to: {output_csv}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute daily weighted sentiment index.")
    parser.add_argument("--input", required=True, help="Input CSV, e.g. data/bitcoin.csv")
    parser.add_argument("--output", required=True, help="Output CSV, e.g. data/bitcoin_daily.csv")
    parser.add_argument("--neutral-band", type=float, default=0.05, help="Neutral threshold band (default: 0.05)")
    args = parser.parse_args()

    compute_daily_sentiment(Path(args.input), Path(args.output), neutral_band=args.neutral_band)


if __name__ == "__main__":
    main()

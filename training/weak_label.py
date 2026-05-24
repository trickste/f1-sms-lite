import argparse
import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))

from app.cleaner import clean_text
from app.detector import detect_message_type
from app.extractor import extract_transaction_fields
from app.rules import apply_category_rules


def weak_label_category(cleaned_text: str, message_type: str) -> str:
    if message_type != "transaction":
        return "Non Transaction"
    rule_category = apply_category_rules(cleaned_text)
    if rule_category:
        return rule_category
    lowered = cleaned_text.lower()
    if any(word in lowered for word in ["refund", "reversal"]):
        return "Refund"
    if any(word in lowered for word in ["loan", "emi", "disbursed"]):
        return "Loan"
    if any(word in lowered for word in ["debited", "credited", "paid", "received", "transferred", "vpa", "upi ref"]):
        return "Transfer"
    return "Unknown"


def create_labelled_dataset(input_path: str, output_path: str) -> pd.DataFrame:
    df = pd.read_csv(input_path)
    required_columns = {"senderAddress", "text"}
    missing = required_columns - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {missing}. Expected at least senderAddress and text.")

    df["senderAddress"] = df["senderAddress"].fillna("").astype(str)
    df["text"] = df["text"].fillna("").astype(str)
    df["clean_text"] = df["text"].apply(clean_text)
    df["message_type"] = df["clean_text"].apply(detect_message_type)

    extracted_records = []
    for _, row in df.iterrows():
        extracted_records.append(extract_transaction_fields(row["text"], row["senderAddress"]))
    extracted_df = pd.DataFrame(extracted_records)
    df = pd.concat([df.reset_index(drop=True), extracted_df.reset_index(drop=True)], axis=1)

    df["category"] = df.apply(lambda row: weak_label_category(row["clean_text"], row["message_type"]), axis=1)

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)

    print(f"Saved labelled dataset to {output_path}")
    print("Rows:", len(df))
    print("\nMessage type distribution:")
    print(df["message_type"].value_counts())
    print("\nCategory distribution:")
    print(df["category"].value_counts())
    return df


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/raw_sms.csv")
    parser.add_argument("--output", default="data/labelled_sms.csv")
    args = parser.parse_args()
    create_labelled_dataset(args.input, args.output)


if __name__ == "__main__":
    main()

import pandas as pd


FILES = [
    "olipop_full.csv",
    "poppi_full.csv",
    "coke_full.csv",
]

OUTPUT_FILE = "task1_final.csv"

REQUIRED_COLUMNS = [
    "URL",
    "list/product page",
    "product name",
    "price",
    "discounted price",
    "position",
    "number of photos",
    "flavor",
    "ingredients",
    "nutrition facts",
]


def main():
    dfs = []

    for file in FILES:
        print(f"Reading {file}...")

        df = pd.read_csv(file)

        # Ensure all required columns exist.
        for col in REQUIRED_COLUMNS:
            if col not in df.columns:
                df[col] = ""

        # Keep only required columns and preserve required order.
        df = df[REQUIRED_COLUMNS]

        # Optional: add source site internally for checking, but not final output.
        dfs.append(df)

        print(f"{file}: {len(df)} rows")

    final_df = pd.concat(dfs, ignore_index=True)

    # Clean NaN values into blanks.
    final_df = final_df.fillna("")

    final_df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")

    print("\nMerged file saved to:", OUTPUT_FILE)
    print("Total rows:", len(final_df))
    print(final_df)


if __name__ == "__main__":
    main()
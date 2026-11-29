import pandas as pd
df = pd.read_csv(r'C:\Users\rajch\Desktop\files to upload\data_centres_final_v1_2.csv')
for col in df.columns:
    non_null = df[col].dropna()
    val = non_null.iloc[0] if len(non_null) > 0 else 'None'
    print(f"{col:25s}: {len(non_null):3d} non-null | sample: {str(val)[:40]}")

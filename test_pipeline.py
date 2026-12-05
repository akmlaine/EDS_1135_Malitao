from analysis.pipeline import (
    load_dataset,
    clean_dataset,
    calculate_cooling_rates,
    calculate_statistics,
    compare_temperature_changes,
    detect_outliers,
    analyze_monthly_temperature,
    analyze_yearly_temperature,
    get_rate_summary
)

df = load_dataset()
df = clean_dataset(df)
df = calculate_cooling_rates(df)

print("DATASET:", df.shape)
print("\nSTATISTICS:")
print(calculate_statistics(df))

print("\nCOOLING/WARMING SUMMARY:")
print(get_rate_summary(df))

print("\nCOMPARISON:")
print(compare_temperature_changes(df))

print("\nOUTLIERS:")
print(detect_outliers(df))

print("\nMONTHLY:")
print(analyze_monthly_temperature(df))

print("\nYEARLY:")
print(analyze_yearly_temperature(df))
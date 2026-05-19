import numpy as np
import pandas as pd
from pathlib import Path

SEED = 42
N_USERS = 50_000
TEST_START = pd.Timestamp('2024-09-01')
TEST_END = pd.Timestamp('2024-09-28')

OUTPUT_DIR = Path(__file__).resolve().parent.parent / 'data' / 'raw'
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def generate_users(n, rng):
    days = (TEST_END - TEST_START).days + 1
    signup_offsets = rng.integers(0, days, size=n)
    signup_dates = TEST_START + pd.to_timedelta(signup_offsets, unit='D')
    platform = rng.choice(['iOS', 'Android'], size=n, p=[0.42, 0.58])
    age_group = rng.choice(['18-24', '25-34', '35-44', '45+'], size=n, p=[0.22, 0.41, 0.25, 0.12])
    city_tier = rng.choice(['tier_1', 'tier_2', 'tier_3'], size=n, p=[0.45, 0.35, 0.20])
    group = rng.choice(['control', 'treatment'], size=n, p=[0.5, 0.5])
    return pd.DataFrame({
        'user_id': np.arange(1, n + 1),
        'signup_date': signup_dates,
        'platform': platform,
        'age_group': age_group,
        'city_tier': city_tier,
        'group': group,
    })


def conversion_probability(users):
    p = np.full(len(users), 0.08)
    p += np.where(users['platform'].values == 'iOS', 0.02, -0.01)
    p += np.where(users['age_group'].values == '25-34', 0.012, 0.0)
    p += np.where(users['age_group'].values == '45+', -0.018, 0.0)
    p += np.where(users['city_tier'].values == 'tier_1', 0.006, 0.0)
    treatment_lift = np.where(
        users['group'].values == 'treatment',
        np.where(users['platform'].values == 'Android', 0.026, 0.014),
        0.0,
    )
    p += treatment_lift
    return np.clip(p, 0.005, 0.5)


def retention_probability(users):
    p = np.full(len(users), 0.45)
    p += np.where(users['group'].values == 'treatment', 0.008, 0.0)
    p += np.where(users['platform'].values == 'iOS', 0.05, -0.02)
    return np.clip(p, 0.05, 0.95)


def ticket_probability(users):
    p = np.full(len(users), 0.05)
    p += np.where(users['group'].values == 'treatment', -0.011, 0.0)
    return np.clip(p, 0.005, 0.3)


def first_transfer_amount(users, rng):
    n = len(users)
    base_log = np.where(users['platform'].values == 'iOS', np.log(60), np.log(45))
    treatment_shift = np.where(users['group'].values == 'treatment', -0.10, 0.0)
    log_amount = base_log + treatment_shift + rng.normal(0, 0.7, n)
    return np.round(np.exp(log_amount), 2)


def main():
    rng = np.random.default_rng(SEED)
    users = generate_users(N_USERS, rng)

    p_conv = conversion_probability(users)
    converted = (rng.random(len(users)) < p_conv).astype(int)

    days_to_transfer = rng.integers(1, 8, size=len(users))
    amounts = first_transfer_amount(users, rng)

    p_ret = retention_probability(users)
    retained = (rng.random(len(users)) < p_ret).astype(int)

    p_tic = ticket_probability(users)
    tickets = (rng.random(len(users)) < p_tic).astype(int)

    users['first_transfer_d7'] = converted
    users['days_to_first_transfer'] = np.where(converted == 1, days_to_transfer, np.nan)
    users['first_transfer_amount'] = np.where(converted == 1, amounts, np.nan)
    users['retained_d7'] = retained
    users['support_ticket_d7'] = tickets
    users['signup_week'] = users['signup_date'].dt.to_period('W').astype(str)

    output_path = OUTPUT_DIR / 'users.csv'
    users.to_csv(output_path, index=False)

    print(f"Generated {len(users):,} users")
    print(f"Saved: {output_path}")
    print()
    print("Group sizes:")
    print(users['group'].value_counts().to_string())
    print()
    print("D7 first transfer rate by group:")
    print(users.groupby('group')['first_transfer_d7'].mean().round(4).to_string())
    print()
    print("D7 first transfer rate by group x platform:")
    print(
        users.groupby(['platform', 'group'])['first_transfer_d7']
        .mean().round(4).to_string()
    )


if __name__ == '__main__':
    main()

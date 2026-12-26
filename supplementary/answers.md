# Supplementary analysis: 12 questions

**Independently developed. These are not the official assignment questions.** Queries: `questions.sql`.

## S01 How large is night demand after launch?

| night_orders | night_share_pct |
|---|---|
| 29,343 | 16.9 |

## S02 What is night margin by city?

| city | orders | margin_per_order | total_margin |
|---|---|---|---|
| Bengaluru | 10,070 | -4.7 | -47,253 |
| Gurugram | 5,239 | -53.5 | -280,222 |
| Hyderabad | 5,061 | -54.7 | -276,700 |
| Mumbai | 8,973 | -12.3 | -110,718 |

## S03 How many night stores made money over the 8 weeks?

| stores | profitable |
|---|---|
| 16 | 0 |

## S04 Which three night stores make the most and lose the most?

| store_id | city | total_margin | orders_per_night |
|---|---|---|---|
| SBEN01 | Bengaluru | -6,753 | 46.2 |
| SBEN00 | Bengaluru | -13,036 | 44.9 |
| SBEN03 | Bengaluru | -13,522 | 44.1 |
| SGUR03 | Gurugram | -70,497 | 23.6 |
| SGUR01 | Gurugram | -70,707 | 23.9 |
| SGUR00 | Gurugram | -70,873 | 22.7 |

## S05 How does margin change hour by hour through the night?

| hr | orders | margin_per_order |
|---|---|---|
| 0 | 12,281 | -24.2 |
| 1 | 8,796 | -24.4 |
| 2 | 5,303 | -24.3 |
| 3 | 2,963 | -25.1 |

## S06 Is the night basket smaller than the day basket?

| period | aov |
|---|---|
| day | 575.3 |
| night | 475.1 |

## S07 How often are orders on time against their own promise?

| period | promise_min | avg_minutes | on_time_pct |
|---|---|---|---|
| day | 10 | 9.1 | 66.6 |
| night | 15 | 12.5 | 80.3 |

## S08 Are night orders cancelled more often?

| period | cancelled_pct |
|---|---|
| day | 2.49 |
| night | 4.1 |

## S09 Are night orders refunded more often?

| period | orders_refunded_pct | refund_pct_of_gmv |
|---|---|---|
| day | 2.99 | 1.81 |
| night | 4.62 | 2.72 |

## S10 How much discount do night orders carry, by promo code?

| promo | orders | avg_discount | margin_per_order |
|---|---|---|---|
| NIGHT15 | 5,317 | 59.8 | -35.5 |
| none | 24,026 | 0 | -21.9 |

## S11 How many night customers come back for a second night order?

| night_customers | repeat_pct |
|---|---|
| 8,968 | 85.7 |

## S12 How much fee revenue did the night waiver give up?

| free_night_orders | fee_not_charged_inr |
|---|---|
| 15,754 | 393,850 |

# Compare recorded order revenue

Use the [synthetic orders](orders.csv). Compare January and February 2026 completed-order net revenue in USD by region and across all regions. Show the monthly recorded amounts and percentage change from January where there is a nonzero baseline.

Use one row per `event_id` when duplicate rows agree. Report any conflicting duplicate for clarification. Exclude refunded and pending orders. Include actual zero amounts and report missing amounts separately. Group blank regions under Unknown and include them in the overall total.

## Expected check

| Region | January recorded | February recorded | Change |
| --- | ---: | ---: | ---: |
| East | $200 | $150 | −25% |
| West | $200 | $200 | 0% |
| Unknown | No recorded orders | $30 | Unavailable |
| All regions | $400 | $380 | −5% |

The 12 input rows include one exact duplicate. The 11 distinct orders include two non-completed orders and nine completed orders. Eight completed orders contribute recorded amounts, including one zero. January has an additional completed West order with a missing amount, so the comparison describes recorded revenue. The overall change is `(380 − 400) / 400 × 100`.

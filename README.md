# Olist Customer Churn & Cohort Retention Analysis

## Business Question
Among Olist customers, what share make a repeat purchase, how does retention
differ across acquisition cohorts, and which factors are associated with
non-returning customers?

## Tools
- SQL (MySQL): cohort retention table, customer-level view, driver views
- Python (pandas, seaborn, SQLite): data loading, EDA, churn window check, cohort heatmap, significance tests
- Power BI: 3-page interactive dashboard

## Dataset
Brazilian E-Commerce Public Dataset by Olist (Kaggle), 9 CSV files,
99,441 orders placed from Sept 2016 to Oct 2018. This analysis uses delivered orders
only, which run to 29 Aug 2018.

Source: https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce

## Key Definitions
- Valid orders: order_status = 'delivered'
- Customer: customer_unique_id (not customer_id, which changes with every order)
- Cohort month: month of the customer's first delivered order
- Repeat purchase: an order on a different calendar date than the first order
  (same-day orders excluded, as they are most likely split carts)
- Churn: no repeat purchase within 90 days of the first order. The 90-day window was
  chosen after comparing 30, 60, 90, 180 and 365 days (repeat rates excluding same-day
  orders: 0.66%, 1.02%, 1.30%, 1.98% and 3.33%). Longer windows leave fewer customers
  with a full window (75,387 at 90 days vs 56,036 at 180 days).
- Eligibility: only customers whose first order is at least 90 days before the data
  cutoff (29 Aug 2018) are counted, so recent customers are not wrongly labelled churned
- Cohorts included: 2017-01 to 2018-08 (2016 excluded, too few customers)
- Note: the 90-day churn metrics use first orders up to 31 May 2018 (cutoff minus
  90 days). Later cohorts appear only in the retention heatmap, for the months observed;
  the 2018-08 cohort has no observable follow-up month yet, so it has no heatmap row.
- Data window: Sept 2016 to 29 Aug 2018 (delivered orders)

## Key Findings
- About 97% of the 93,358 customers placed only one order. The 90-day repeat rate is
  1.30% (95% CI about 1.22% to 1.38%), counting only customers with a full 90-day
  window and excluding same-day orders.
- In every cohort, the share of customers returning in any single month after their
  first order stayed below 1%, with no clear trend. Early cohorts are small, so their
  swings are noisy. (The cumulative 90-day repeat rate is 1.30%.)
- Review score of the first order is the clearer of the two signals tested. Customers
  with 1-2 star reviews repeat at 1.02% vs 1.37% for 4-5 star customers (two-proportion
  z-test, p = 0.004). The star-level rate rises from 1.00% (1-star) to 1.43% (5-star).
  The effect is statistically significant but small, and it is an association, not
  proof of cause.
- Late first deliveries show a slightly lower repeat rate (1.06% vs 1.32% for on-time),
  but the gap is not statistically significant at the 5% level (two-proportion z-test,
  p = 0.073). Delay size also shows no consistent gradient, so delivery delay is at
  most a weak signal.
- Overall, neither of the two factors tested strongly explains repeat purchases.
  Possible next steps are to test acquisition channel, product category and
  post-purchase engagement as drivers; these were not analysed in this project.

![Cohort retention heatmap](cohort_heatmap.png)

## Dashboard
![Overview](powerbi/page1_overview.png)
![Cohort retention](powerbi/page2_cohort.png)
![Churn drivers](powerbi/page3_drivers.png)

## Insights and Recommendations

### 1. Repeat purchase is rare, so retention targets should be realistic
- **Finding:** Olist is mostly a one-time-purchase marketplace.
- **Evidence:** 97.0% of customers (90,557 of 93,358) ordered once. Among the 75,387
  customers with a full 90-day window, only 1.30% (978) bought again within 90 days.
  In every cohort, the return rate in any single month stayed below 1%.
- **Recommendation:** Set retention goals from this baseline (1.3% at 90 days), and
  test drivers such as product category and acquisition channel in a follow-up
  analysis. Test any retention campaign with a holdout group before scaling it.

### 2. Satisfied customers are a sensible audience to test for repeat-purchase campaigns
- **Finding:** Review score of the first order is the clearer of the two signals tested.
  The gap is statistically significant but small.
- **Evidence:** The 90-day repeat rate rises from 1.00% (1-star) to 1.43% (5-star).
  Customers with 4-5 star reviews (78% of eligible customers with a review score)
  repeat at 1.37%, vs 1.02% for 1-2 stars (p = 0.004).
- **Recommendation:** Target 4-5 star customers with a follow-up offer and measure
  uplift with an A/B test. Use 1-2 star reviews to trigger service recovery, but
  expect a small absolute gain, because the gap between groups is small.

### 3. Delivery delay is, at most, a weak retention signal
- **Finding:** Late first deliveries are linked to slightly lower repeat rates, but
  the difference is not statistically significant and the pattern is not consistent.
- **Evidence:** 8.8% of eligible customers received a late first delivery. Their repeat
  rate is 1.06% vs 1.32% for on-time (p = 0.073, not significant at the 5% level).
  Delay size shows no gradient (the 4-7 days late bucket has only 12 repeaters).
- **Recommendation:** Do not justify logistics investment on retention grounds alone.
  Keep monitoring delays and test whether late delivery drives low review scores (this
  link was not analysed here).

### 4. Retention reporting should exclude same-day orders
- **Finding:** Same-day orders inflate repeat rates.
- **Evidence:** 829 of 2,801 apparent repeat customers (30%) placed their second order
  on the same day as their first, most likely split carts.
- **Recommendation:** Count a repeat purchase only when it happens on a different date.

## Limitations
- Data covers about two years, and only delivered orders are used.
- Findings are associations, not causal effects. Recommendations are hypotheses to be
  validated with A/B tests.
- Some groups (for example 4-7 days late) have very few repeaters, so their
  rates are unreliable.
- Group differences were tested with two-proportion z-tests (see `significance_test.py`),
  without correction for multiple comparisons.
- The 95% interval for the overall repeat rate is a Wilson confidence interval.
- 533 eligible customers have no review score and 2 have no delivery-delay value; they
  are left out of the review and delivery comparisons.
- No data on marketing channel, product category or price was used, so important
  drivers of repeat purchase may be missing.
- The repeat rate is very low (1.30%), so small differences between groups rest on
  few repeaters.
- Early cohorts (2017-01 to 2017-03) are small, so their retention cells are noisy.
- Months are calendar-month differences, so "month 1" includes customers who returned
  only a few days later (for example, 28th to 2nd).

## Project Structure
- `data/raw/` : original CSV files (not uploaded to GitHub)
- `olist.db` : SQLite database created by `load_to_sqlite.py` (not uploaded to GitHub)
- `sql/mysql_olist_analysis.sql` : MySQL tables, cohort retention table, customer view, driver views
- `sql/cohort_retention.sql` : SQLite version of the cohort query, used by the Python scripts
- `load_to_sqlite.py`, `eda_checks.py` : loading and exploration
- `build_customer_table.py` : customer-level feature table (`customer_features.csv`, included in the repo)
- `phase4_window_check.py` : churn window decision (reads `customer_features.csv`)
- `cohort_matrix.py`, `cohort_heatmap.py` : cohort retention matrix and heatmap
- `retention_matrix.csv` : cohort retention matrix, output of `cohort_matrix.py`
- `significance_test.py` : sanity checks, Wilson CI and two-proportion z-tests for the delivery and review comparisons
- `powerbi/olist_dashboard.pbix` : Power BI dashboard; screenshots are in the same folder
- `requirements.txt` : Python dependencies

## How to Reproduce
1. Download the dataset from Kaggle (link in the Dataset section) and place the 9 CSVs in `data/raw/`.
2. Install dependencies: `pip install -r requirements.txt`.
3. Run `load_to_sqlite.py`, then the other scripts in the order listed under Project Structure.
4. Run `sql/mysql_olist_analysis.sql` in MySQL for the SQL layer.
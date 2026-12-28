# Exploratory Data Analysis (EDA) — US Accidents

## 1. Objective

This document summarizes the exploratory analysis of the **US Accidents** dataset, which will be used to develop a classification model capable of predicting traffic accident severity (`Severity`) using a Random Forest algorithm.

The purpose of this stage is to understand the dataset's structure, quality, and distributions, identify relevant issues, and establish initial decisions for data preprocessing and feature engineering.

> This EDA is limited to the analyses performed so far. The observations are exploratory findings, not definitive data-cleaning rules or evidence of causal relationships.

## 2. Dataset Overview

The dataset contains **7,728,394 records** and **47 columns**.

| Characteristic | Result |
|---|---:|
| Number of records | 7,728,394 |
| Number of columns | 47 |
| Earliest accident date | 2016-01-14 |
| Latest accident date | 2023-03-31 |
| Duplicate IDs | 0 |
| Invalid start dates | 0 |
| Records where end time precedes start time | 0 |

The columns include information about:

- **Identification and source:** `ID`, `Source`.
- **Target variable:** `Severity`.
- **Time:** `Start_Time`, `End_Time`, `Weather_Timestamp`.
- **Location:** coordinates, street, city, county, state, and ZIP code.
- **Weather conditions:** temperature, wind chill, humidity, pressure, visibility, wind, and precipitation.
- **Road infrastructure and conditions:** traffic signals, crossings, stations, junctions, and other boolean indicators.
- **Lighting conditions:** `Sunrise_Sunset` and the twilight variables.

The detected data types are `VARCHAR`, `BIGINT`, `DOUBLE`, and `BOOLEAN`. The date columns are stored as strings (`VARCHAR`), so they will need to be converted to datetime types before extracting temporal features.

## 3. Target Variable Distribution

The target variable is `Severity`, which contains four classes.

| Severity | Records | Percentage |
|---:|---:|---:|
| 1 | 67,366 | 0.87% |
| 2 | 6,156,981 | 79.67% |
| 3 | 1,299,337 | 16.81% |
| 4 | 204,710 | 2.65% |
| **Total** | **7,728,394** | **100%** |

Class 2 accounts for almost 80% of all records. Therefore, the dataset presents a **significant class imbalance**.

### Implications for Modeling

Accuracy alone will not be sufficient to evaluate the model. A classifier that always predicted class 2 would achieve approximately **79.67% accuracy**, without correctly identifying the other classes.

The evaluation will prioritize:

- **Macro F1:** provides an average performance measure across classes without allowing the majority class to dominate the result.
- **Precision and recall per class:** help analyze errors associated with each severity level.
- **Confusion matrix:** shows which classes the model tends to confuse.
- **Accuracy:** will be retained as a complementary metric.

We may also experiment with `class_weight="balanced"` in Random Forest, but its effectiveness must be verified through evaluation rather than assumed.

## 4. Data Quality

### 4.1 Duplicate Values

No duplicate IDs were found: all **7,728,394 records have unique identifiers**.

This does not prove that there are no repeated accidents represented by different IDs, but it confirms that the `ID` column contains unique values.

### 4.2 Missing Values

The columns with the highest number of missing values are:

| Column | Missing Values | Percentage |
|---|---:|---:|
| `End_Lng` | 3,402,762 | 44.03% |
| `End_Lat` | 3,402,762 | 44.03% |
| `Precipitation(in)` | 2,203,586 | 28.51% |
| `Wind_Chill(F)` | 1,999,019 | 25.87% |
| `Wind_Speed(mph)` | 571,233 | 7.39% |
| `Visibility(mi)` | 177,098 | 2.29% |
| `Wind_Direction` | 175,206 | 2.27% |
| `Humidity(%)` | 174,144 | 2.25% |
| `Weather_Condition` | 173,459 | 2.24% |
| `Temperature(F)` | 163,853 | 2.12% |
| `Pressure(in)` | 140,679 | 1.82% |
| `Weather_Timestamp` | 120,228 | 1.56% |

The remaining columns have missing-value percentages below 0.31%, or contain no missing values.

Only **3,554,549 records (45.99%)** are complete. The remaining **4,173,845 records (54.01%)** contain at least one missing value.

### Initial Decisions

- All incomplete rows will not be removed, since doing so would result in losing more than half of the dataset.
- `End_Lat` and `End_Lng` require a specific decision due to their 44.03% missing-value rate.
- `Precipitation(in)` and `Wind_Chill(F)` will require a missing-value treatment strategy if retained.
- Weather variables with lower missing-value percentages will also require treatment, but there is no reason to discard them automatically.
- Any imputation strategy must be fitted using only the training data to prevent data leakage.

## 5. Feature Cardinality

Cardinality helps identify columns with many distinct values and determine how they should be represented.

### 5.1 High-Cardinality Features

| Column | Unique Values |
|---|---:|
| `ID` | 7,728,394 |
| `End_Time` | 6,705,355 |
| `Start_Time` | 6,131,796 |
| `Description` | 3,761,578 |
| `Start_Lng` | 2,482,533 |
| `Start_Lat` | 2,428,358 |
| `End_Lng` | 1,605,789 |
| `End_Lat` | 1,568,172 |
| `Weather_Timestamp` | 941,331 |
| `Zipcode` | 825,094 |
| `Street` | 336,306 |
| `City` | 13,678 |
| `County` | 1,871 |
| `Airport_Code` | 2,045 |

These columns should not be indiscriminately encoded using One-Hot Encoding. In particular:

- `ID` is an identifier and will not be used as a predictive feature.
- `Description` is free text with millions of distinct values; One-Hot Encoding will not be applied directly.
- `Zipcode` and `Street` have excessively high cardinality for an initial One-Hot Encoding approach.
- `City` also has considerable cardinality and will initially be excluded or evaluated later using a specific encoding strategy.
- Geographic coordinates will be treated as numerical variables, not categorical features.

### 5.2 Moderate- and Low-Cardinality Categorical Features

| Column | Unique Values |
|---|---:|
| `State` | 49 |
| `Timezone` | 4 |
| `Source` | 3 |
| `Wind_Direction` | 24 |
| `Weather_Condition` | 144 |
| `Sunrise_Sunset` | 2 |
| `Civil_Twilight` | 2 |
| `Nautical_Twilight` | 2 |
| `Astronomical_Twilight` | 2 |

`State` and `Source` are candidates for categorical encoding. Boolean variables can be retained as binary values. `Weather_Condition` and `Wind_Direction` will require an appropriate categorical encoding strategy.

`Country` and `Turning_Loop` contain only one unique value in this dataset. Since they have no variability, they provide no information for distinguishing records and will be excluded from the initial model.

## 6. Numerical Feature Analysis

The minimum, mean, standard deviation, quartiles, 95th percentile, and maximum were calculated for the main numerical variables.

| Feature | Min | Mean | Median | Q75 | Q95 | Max |
|---|---:|---:|---:|---:|---:|---:|
| `Distance(mi)` | 0.00 | 0.56 | 0.03 | 0.46 | 2.68 | 441.75 |
| `Temperature(F)` | -89.00 | 61.66 | 63.83 | 76.10 | 88.74 | 207.00 |
| `Wind_Chill(F)` | -89.00 | 58.25 | 62.11 | 75.29 | 88.43 | 207.00 |
| `Humidity(%)` | 1.00 | 64.83 | 67.02 | 84.03 | 96.86 | 100.00 |
| `Pressure(in)` | 0.00 | 29.54 | 29.86 | 30.03 | 30.26 | 58.63 |
| `Visibility(mi)` | 0.00 | 9.09 | 10.00 | 10.00 | 10.00 | 140.00 |
| `Wind_Speed(mph)` | 0.00 | 7.69 | 7.00 | 10.29 | 16.94 | 1087.00 |
| `Precipitation(in)` | 0.00 | 0.01 | 0.00 | 0.00 | 0.03 | 36.47 |

### Observations

- `Distance(mi)` has a median of 0.03 miles and a mean of 0.56. This difference, together with the maximum value of 441.75, indicates a highly skewed distribution with extreme values.
- `Temperature(F)` and `Wind_Chill(F)` reach a maximum of 207 °F. This value should be investigated before deciding whether it represents an error.
- `Pressure(in)` has a minimum of 0 and a maximum of 58.63; both extremes require validation.
- `Visibility(mi)` has identical Q25, median, Q75, and Q95 values of 10. This indicates a strong concentration of observations at that value. The maximum of 140 requires investigation.
- `Wind_Speed(mph)` reaches 1087 mph, an extreme value that will likely require validation.
- `Precipitation(in)` has a median and Q75 of zero, while its maximum is 36.47. Its distribution is heavily concentrated at zero and contains extreme values.

### Initial Decisions

Extreme values will not be removed automatically. First, we need to determine whether they represent recording errors, invalid values, or actual observations. Validation rules for physical variables will be established before applying any correction or filtering.

Random Forest does not generally require feature scaling as a prerequisite, so `StandardScaler` will not be applied automatically.

## 7. Temporal Analysis

### 7.1 Date Validation

`Start_Time` was successfully converted to datetime for all **7,728,394 records**.

| Indicator | Result |
|---|---:|
| Total records | 7,728,394 |
| Valid dates | 7,728,394 |
| Invalid dates | 0 |
| Earliest date | 2016-01-14 20:18:33 |
| Latest date | 2023-03-31 23:30:00 |
| Records where `End_Time` precedes `Start_Time` | 0 |

No invalid dates or inconsistencies in the chronological order of start and end times were detected.

### 7.2 Accidents by Hour

| Hour | Records | Percentage |
|---:|---:|---:|
| 00 | 112,378 | 1.45% |
| 01 | 97,071 | 1.26% |
| 02 | 93,227 | 1.21% |
| 03 | 83,863 | 1.09% |
| 04 | 159,852 | 2.07% |
| 05 | 228,182 | 2.95% |
| 06 | 405,837 | 5.25% |
| 07 | 587,472 | 7.60% |
| 08 | 577,576 | 7.47% |
| 09 | 363,034 | 4.70% |
| 10 | 342,706 | 4.43% |
| 11 | 355,040 | 4.59% |
| 12 | 355,001 | 4.59% |
| 13 | 396,445 | 5.13% |
| 14 | 448,846 | 5.81% |
| 15 | 525,855 | 6.80% |
| 16 | 581,969 | 7.53% |
| 17 | 576,015 | 7.45% |
| 18 | 432,042 | 5.59% |
| 19 | 295,121 | 3.82% |
| 20 | 225,226 | 2.91% |
| 21 | 191,452 | 2.48% |
| 22 | 167,645 | 2.17% |
| 23 | 126,539 | 1.64% |

The lowest concentration of records occurs during the early morning, particularly between 01:00 and 03:00. The highest percentages appear at 07:00, 08:00, 16:00, and 17:00.

This describes the distribution of records in the dataset; by itself, it does not demonstrate that time of day causes greater accident severity or represents accident rates relative to traffic volume.

### 7.3 Accidents by Month

| Month | Records | Percentage |
|---|---:|---:|
| January | 751,946 | 9.73% |
| February | 658,984 | 8.53% |
| March | 554,595 | 7.18% |
| April | 587,300 | 7.60% |
| May | 558,176 | 7.22% |
| June | 571,373 | 7.39% |
| July | 512,335 | 6.63% |
| August | 599,666 | 7.76% |
| September | 651,381 | 8.43% |
| October | 675,130 | 8.74% |
| November | 760,165 | 9.84% |
| December | 847,343 | 10.96% |

December has the highest number of records (10.96%), followed by November (9.84%) and January (9.73%). July has the lowest percentage (6.63%).

**Caution:** these percentages aggregate all years in the dataset. They do not, by themselves, establish seasonality because they may be affected by differences in the number of records available for each year. A more rigorous seasonality analysis would require comparing months within individual years.

### 7.4 Temporal Feature Engineering

The following features are initially considered from `Start_Time`:

- `hour`: hour of the accident.
- `day_of_week`: day of the week.
- `month`: month.
- `year`: year.
- `is_weekend`: weekend indicator.
- `hour_sin` and `hour_cos`: cyclical representation of the hour.
- `month_sin` and `month_cos`: cyclical representation of the month.

Cyclical encoding preserves the proximity between values separated by the cycle boundary, such as 23:00 and 00:00.

`End_Time` will initially be excluded if the goal is to predict severity at the beginning of an accident, since this information would not yet be available at prediction time.

## 8. Initial Preprocessing Decisions

The following decisions provide a starting point for the first experiment. They may be revised after model evaluation.

| Feature or Group | Initial Decision | Reason |
|---|---|---|
| `ID` | Exclude | Unique identifier with no direct predictive value. |
| `Severity` | Keep as target | Variable to be predicted. |
| `Start_Time` | Transform | Extract temporal features. |
| `End_Time` | Initially exclude | Would not be available when predicting at accident onset. |
| `Start_Lat`, `Start_Lng` | Keep | Coordinates of the accident's starting location. |
| `End_Lat`, `End_Lng` | Evaluate before use | Have 44.03% missing values, and their availability at prediction time must be clarified. |
| Weather variables | Initially keep | May provide context about accident conditions; require missing-value and outlier treatment. |
| `Description` | Exclude from the first model | Free text with very high cardinality. |
| `Zipcode`, `Street` | Exclude from the first model | High cardinality for direct One-Hot Encoding. |
| `City` | Initially exclude | 13,678 unique values; requires a specific strategy. |
| `State`, `Source` | Evaluate for categorical encoding | Moderate or low cardinality. |
| `Weather_Condition`, `Wind_Direction` | Encode | Categorical variables with multiple values. |
| Infrastructure boolean variables | Initially keep | Represent road and infrastructure conditions. |
| Twilight and `Sunrise_Sunset` variables | Initially keep | Represent lighting conditions. |
| `Country`, `Turning_Loop` | Exclude | No variability in this dataset. |

### Preventing Data Leakage

The prediction time must be formally defined before finalizing feature selection. If the model is intended to predict severity when an accident is first recorded, only variables reasonably available at that moment should be used.

Additionally, transformations that learn parameters from the data — such as imputation and encoding — must be fitted using the training set and then applied to the validation or test set. This will be implemented through a preprocessing pipeline.

## 9. EDA Conclusions

The initial inspection leads to the following conclusions:

1. The dataset is considerably large, containing more than 7.7 million records and 47 columns.
2. No duplicate IDs or invalid start dates were found.
3. `Severity` is strongly imbalanced: class 2 represents 79.67% of the data.
4. Removing all rows containing missing values would result in losing 54.01% of the dataset, so a missing-value treatment strategy is necessary.
5. Final coordinates, precipitation, and wind chill contain the highest percentages of missing values.
6. Some columns have excessively high cardinality for direct One-Hot Encoding.
7. Several numerical variables contain extreme values that must be validated before deciding whether to correct or remove them.
8. Temporal variables offer straightforward feature engineering opportunities, particularly through component extraction and cyclical encoding.

## 10. Next Steps

With the initial EDA completed, the project can move toward data preparation and modeling:

1. Formally define the prediction time and review the availability of each feature.
2. Establish validation rules for numerical ranges and extreme values.
3. Implement temporal transformations.
4. Define missing-value and categorical-feature treatment strategies.
5. Split the data into training and test sets while preventing data leakage.
6. Build a preprocessing pipeline and train an initial Random Forest model.
7. Evaluate it using Macro F1, per-class metrics, and a confusion matrix, comparing its performance against the majority-class baseline.

---

**Note:** This document reflects the results of the exploratory inspection currently available. Decisions marked as initial must be confirmed during data validation and modeling experiments.
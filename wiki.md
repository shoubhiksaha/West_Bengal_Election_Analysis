# Wiki: West Bengal Election Analysis

## Project Purpose

This project is an interactive election analytics dashboard built with Streamlit. It helps explore booth-level election patterns across multiple West Bengal constituencies and election years. The system is built around two major components:

1. **Data preparation** with `process_data.py`
2. **Interactive analysis** with `app.py`

The goal is to transform raw constituency CSV files into a consistent dataset and then present that data in a dashboard for historical analysis, booth comparison, and scenario planning.

## What the Project Does

The application allows users to:

- Select a constituency
- Inspect election data by year
- Compare vote shares of major parties
- Analyze booth-level margins
- Filter booths by winner and margin
- Inspect voting patterns across years for a specific booth
- Simulate swing scenarios for BJP and TMC
- Identify strategic booth categories such as offensive, defensive, and stronghold areas

## Repository Workflow

### 1. Raw Data Input
The raw data is expected inside the `Data/` directory.

Each constituency should have its own folder, and each year should be stored in a separate CSV file.

Example layout:

```text
Data/
  Champdani/
    2016.csv
    2019.csv
    2021.csv
    2024.csv
  Chuchura/
    2016.csv
    2019.csv
    2021.csv
    2024.csv
```

### 2. Data Cleaning and Normalization
The `process_data.py` script:

- Reads raw CSVs without assuming a fixed header layout
- Applies year-specific parsing rules
- Applies constituency-specific overrides when a file structure differs
- Cleans numbers that may contain OCR errors or punctuation artifacts
- Standardizes booth values
- Merges auxiliary booth entries when needed
- Derives winning party, margin, and margin percentage
- Saves the final cleaned dataset as `cleaned_election_data.csv`

### 3. Dashboard Rendering
The `app.py` application reads the cleaned file and provides interactive charts and tables.

## Data Processing Logic

### Year Configurations
The cleaning script contains year-based parsing configurations for:

- 2016
- 2019
- 2021
- 2024

These configurations define:

- Which row contains the effective header
- Which columns contain booth and party vote values
- Which column holds the total valid vote count

### Constituency Overrides
Some constituencies use custom layouts. The script includes explicit overrides for:

- `Chuchura`
- `Chandannagar`

These overrides allow the parser to correctly interpret columns that do not match the default configuration.

## Data Schema After Processing

The cleaned dataset contains booth-level records with these fields:

- `Constituency`
- `Year`
- `Booth`
- `IsAux`
- `TMC`
- `BJP`
- `CPM`
- `INC`
- `Others`
- `TotalVotes`
- `Winner`
- `Margin`
- `Margin%`

## Dashboard Sections

### Sidebar Controls
The sidebar provides:

- Constituency selector
- Year selector
- Swing simulation sliders for BJP and TMC
- Reload data button

### KPI Summary
At the top of the dashboard, the app displays:

- Total votes
- BJP votes projected under swing assumptions
- TMC votes projected under swing assumptions
- Lead margin between BJP and TMC

### Historical Analysis Tab
This tab shows:

- Party vote share trends across years
- Year-over-year vote share changes
- Booth-wise margin chart for the selected year

### Booth Insights Tab
This tab includes:

- Lead distribution chart
- Sort options for booth ordering
- Option to view margins as votes or percentage
- Comparison of third-party performance
- Table view of filtered booth data
- Deep dive chart for a selected booth across years

### Path to Victory Tab
This tab provides strategy-oriented analysis:

- **Defensive booths**: BJP leads by less than 5%
- **Offensive booths**: Opposition leads by less than 5%
- **Strongholds**: BJP leads by more than 15%
- Historical BJP win summary by booth

## Swing Simulation Logic

The app includes a simplified zero-sum swing model:

- Users can assign a positive or negative swing to BJP and TMC
- Vote changes are computed as a percentage of total votes
- The remainder is absorbed by the combined “Others” pool
- The app recalculates a provisional winner and margin

This is useful for scenario exploration rather than precise forecasting.

## Dependencies

The project currently depends on:

- `streamlit`
- `pandas`
- `plotly`
- `matplotlib`

## How to Run Locally

### Clean the data
```bash
python process_data.py
```

### Start the app
```bash
streamlit run app.py
```

## Common Issues

### Data file missing
If the app says the data file is missing, run `process_data.py` first.

### Constituency not found
If no constituency column exists in the cleaned data, check the input CSV structure and the processing rules.

### Empty year selection
If a constituency has no records after filtering, verify that its CSV files are present and properly formatted.

## Suggested Improvements

Potential next steps for the project:

- Add support for more constituencies and years
- Include turnout and turnout change analysis
- Track alliance and independents separately
- Export dashboard insights as PDF or image reports
- Replace the simple swing model with probabilistic forecasting
- Add a map view for spatial booth analysis

## Maintainer Notes

When adding a new constituency or year:

1. Place the CSV file in `Data/<Constituency>/YYYY.csv`
2. Update `YEAR_CONFIGS` if the year format differs
3. Add a `FILE_OVERRIDES` entry if the constituency layout is unique
4. Run `process_data.py`
5. Verify the resulting `cleaned_election_data.csv`
6. Launch the Streamlit app and test filtering across years

## Project Summary

This repository turns raw booth-level election CSV files into an interactive analytical dashboard for West Bengal constituency research. It is especially useful for identifying vote-share trends, competitive booths, and scenario-based campaign strategy.

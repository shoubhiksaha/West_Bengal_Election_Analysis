# West Bengal Election Analysis

A Streamlit-based election analytics dashboard for exploring booth-level voting patterns in West Bengal constituencies across multiple election years. The project cleans raw constituency CSV files and transforms them into a normalized dataset for interactive analysis.

## Live App

🌐 **https://westbengalelectionanalysis.streamlit.app/**

## Overview

This application helps users understand constituency-level election trends through:

- Historical vote-share analysis by year
- Booth-wise margin exploration
- Party comparison charts
- Swing simulation for scenario planning
- Strategy recommendations based on booth risk profiles

The project currently focuses on constituency datasets stored in the `Data/` directory and produces a normalized `cleaned_election_data.csv` file for the dashboard.

## Features

### 1. Data Processing Pipeline
The `process_data.py` script reads constituency CSV files from a structured directory layout, cleans OCR-style numeric inconsistencies, and outputs a unified dataset.

### 2. Interactive Dashboard
The `app.py` Streamlit app provides:

- Constituency selection
- Year-based filtering
- KPI cards for total votes, BJP votes, TMC votes, and lead margin
- Historical vote-share trend charts
- Booth-wise margin visualizations
- Detailed booth tables and filters
- Deep-dive charts for specific booths
- Victory path analysis with offensive, defensive, and stronghold classifications
- Swing simulation for BJP and TMC vote changes

### 3. Constituency-Specific Handling
The data pipeline includes custom parsing overrides for constituencies where the source CSV format differs from the default structure.

## Repository Structure

```text
West_Bengal_Election_Analysis/
├── Data/
│   └── <Constituency>/
│       ├── 2016.csv
│       ├── 2019.csv
│       ├── 2021.csv
│       └── 2024.csv
├── app.py
├── process_data.py
├── cleaned_election_data.csv
├── requirements.txt
└── README.md
```

## Tech Stack

- **Python**
- **Streamlit** for the web dashboard
- **Pandas** for data cleaning and analysis
- **Plotly** for interactive visualizations
- **Matplotlib** listed in requirements, if needed for additional analysis or future extensions

## Data Flow

1. Raw constituency CSV files are placed in the `Data/<Constituency>/` folders.
2. `process_data.py` reads and cleans the raw files.
3. The script generates `cleaned_election_data.csv`.
4. `app.py` loads the cleaned CSV and renders the dashboard.

## Data Schema

The processed dataset includes the following columns:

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

## How the Processing Works

The cleaning script:

- Detects different year-based CSV layouts
- Applies constituency-specific overrides where required
- Cleans OCR-like numeric issues such as merged decimals, commas, and stray negative signs
- Standardizes booth names and handles auxiliary booths
- Derives winner, margin, and margin percentage for each booth

## Dashboard Highlights

### Historical Analysis
Compares vote share trends across years and displays booth-level margin bars.

### Booth Insights
Lets users sort booths by margin, vote count, or third-party vote strength and inspect detailed booth data.

### Path to Victory 2026
Segments booths into:

- **Defensive booths**: BJP leads by less than 5%
- **Offensive booths**: Opposition leads by less than 5%
- **Strongholds**: BJP leads by more than 15%

### Swing Simulation
Users can test simple BJP and TMC swing assumptions to see how projected totals and winner classifications change.

## Installation

### 1. Clone the repository
```bash
git clone https://github.com/shoubhiksaha/West_Bengal_Election_Analysis.git
cd West_Bengal_Election_Analysis
```

### 2. Create a virtual environment
```bash
python -m venv .venv
```

### 3. Activate the environment

**Windows**
```bash
.venv\Scripts\activate
```

**macOS/Linux**
```bash
source .venv/bin/activate
```

### 4. Install dependencies
```bash
pip install -r requirements.txt
```

## Usage

### Step 1: Prepare data
Ensure your raw CSV files are arranged as:

```text
Data/
  ConstituencyName/
    2016.csv
    2019.csv
    2021.csv
    2024.csv
```

### Step 2: Generate the cleaned dataset
```bash
python process_data.py
```

This creates `cleaned_election_data.csv` in the project root.

### Step 3: Launch the dashboard
```bash
streamlit run app.py
```

## Notes on Data Quality

- The cleaning script is built to handle inconsistent CSV layouts and OCR noise.
- Constituency-specific overrides are already defined for certain known data formats.
- If a constituency CSV is missing, the script will skip that file and continue processing the rest.

## Extending the Project

Possible future improvements include:

- Adding more constituencies and years
- Supporting additional parties or alliance categories
- Introducing turnout and demographic analysis
- Exporting charts and summaries as reports
- Improving prediction logic with statistical modeling

## License

No license file is currently included. Add one if you want to make reuse or distribution terms explicit.

## Acknowledgements

This project was built for interactive electoral analysis and strategy exploration using cleaned booth-level constituency data from West Bengal elections.

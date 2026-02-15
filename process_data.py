import pandas as pd
import re
import os

# Base configuration for column structures per year
# This assumes the column layout depends on the Year, not the Constituency.
YEAR_CONFIGS = {
    2016: { # Validated for Champdani, Chuchura, Chandannagar
        "header_row": 1,
        "cols": { "booth": 1, "inc": 2, "tmc": 3, "bjp": 4, "others_start": 5, "total_valid": -5 },
        "total_valid_idx": 6
    },
    2019: { # Default (Champdani)
        "header_row": 1,
        "cols": { "booth": 1, "tmc": 2, "cpm": 3, "bjp": 4, "inc": 5 },
        "total_valid_idx": 13 
    },
    2021: { # Validated
        "header_row": 1,
        "cols": { "booth": 1, "tmc": 2, "inc": 3, "bjp": 4 },
        "total_valid_idx": 9
    },
    2024: { # Validated
        "header_row": 1,
        "cols": { "booth": 1, "bjp": 2, "tmc": 3, "cpm": 4 },
        "total_valid_idx": 14 
    }
}

# Specific overrides for constituencies where data format differs from default
# Each constituency has different candidate column orderings per year.
FILE_OVERRIDES = {
    "Chuchura": {
        2016: {
            "header_row": 1,
            # Col2=TMC(Asit Mazumder), Col3=BJP(Champa Chakraborty), Col4=AIFB/Others(Pranab Kumar Ghosh)
            "cols": { "booth": 1, "tmc": 2, "bjp": 3, "others_start": 4 },
            "total_valid_idx": 7
        },
        2019: {
            "header_row": 2, # Data starts at Index 3 (Booth 1)
            # Col2=INC, Col3=CPM, Col5=TMC, Col6=BJP
            "cols": { "booth": 1, "inc": 2, "cpm": 3, "tmc": 5, "bjp": 6 },
            "total_valid_idx": 11
        },
        2021: {
            "header_row": 1,
            # Col2=TMC(Asit Mazumder), Col5=BJP(Locket Chatterjee)
            "cols": { "booth": 1, "tmc": 2, "bjp": 5 },
            "total_valid_idx": 11
        },
        2024: {
            "header_row": 1,
            # Col2=CPM(Manadip Ghosh), Col4=TMC(Rachna Banerjee), Col5=BJP(Locket Chatterjee)
            "cols": { "booth": 1, "cpm": 2, "tmc": 4, "bjp": 5 },
            "total_valid_idx": 14
        }
    },
    "Chandannagar": {
        2016: {
            "header_row": 1,
            # Col2=TMC(Indranil Sen), Col3=CPM(Gautam Sarkar), Col4=BJP(Tandra Bhattacharjee)
            "cols": { "booth": 1, "tmc": 2, "cpm": 3, "bjp": 4 },
            "total_valid_idx": 7
        },
        2019: {
            "header_row": 1, # Data starts at Index 2 (Booth 1)
            # Col0=Booth, Col1=INC, Col2=CPM, Col4=TMC, Col5=BJP
            "cols": { "booth": 0, "inc": 1, "cpm": 2, "tmc": 4, "bjp": 5 },
            "total_valid_idx": 10
        },
        2021: {
            "header_row": 1,
            # Col2=TMC(Indranil Sen), Col3=CPM(Gautam Sarkar), Col4=BJP(Deepanjan)
            "cols": { "booth": 1, "tmc": 2, "cpm": 3, "bjp": 4 },
            "total_valid_idx": 10
        },
        2024: {
            "header_row": 1,
            # Col2=CPM(Manamp Ghosh), Col4=TMC(Rachna Banerjee), Col5=BJP(Locket Chatterjee)
            "cols": { "booth": 1, "cpm": 2, "tmc": 4, "bjp": 5 },
            "total_valid_idx": 14
        }
    }
}


def clean_number(val):
    """
    Robust cleaning for OCR'd numbers.
    Handles '28.4' -> 284 (OCR merge), '-118' -> 118, '1,234' -> 1234.
    Also handles '352.0' -> 352 (Pandas float formatting).
    """
    if val is None:
        return 0
    s = str(val).strip()
    if not s or s.lower() in ['nan', 'none']:
        return 0
    
    # Try interpreting as standard float first (e.g. 352.0 -> 352)
    try:
        f = float(s.replace(',', ''))
        if f.is_integer():
            return int(f)
    except:
        pass
    
    # Fallback to OCR merging logic (28.4 -> 284)
    try:
        clean_s = s.replace(',', '').replace('.', '').replace('-', '')
        return int(float(clean_s))
    except ValueError:
        return 0

def clean_booth_name(booth_val):
    """
    Standardize booth names.
    Returns: cleaned_booth_number (int/str), is_aux (bool)
    """
    s = str(booth_val).strip()
    if not s or s.lower() in ['total', 'nan', 'none']:
        return None, False
    
    # Check for Aux (e.g., 5A)
    match = re.match(r'^(\d+)[Aa]$', s)
    if match:
        return int(match.group(1)), True
    
    try:
        val = clean_number(s)
        # Relaxed filter for bigger constituencies
        if val > 500: 
            return None, False 
        return val, False 
    except ValueError:
        return None, None

def process_file(year, file_path, constituency, default_config):
    # Check for Override
    config = default_config
    if constituency in FILE_OVERRIDES and year in FILE_OVERRIDES[constituency]:
        config = FILE_OVERRIDES[constituency][year]
        print(f"  -> Using Custom Config for {constituency} {year}")
    
    print(f"Processing {constituency} - {year} from {file_path}...")
    
    try:
        # Read without header first to locate the real header
        df_raw = pd.read_csv(file_path, header=None)
    except Exception as e:
        print(f"  Error reading CSV: {e}")
        return pd.DataFrame() # Return empty on read failure
    
    # Data starts after header
    data_start_idx = config['header_row'] + 1
    if len(df_raw) <= data_start_idx:
        return pd.DataFrame()

    df = df_raw.iloc[data_start_idx:].copy()
    
    records = []
    
    for _, row in df.iterrows():
        # Check first column for "Total" label
        if isinstance(row[0], str) and "total" in row[0].lower():
             continue
             
        # Extract Booth
        try:
            booth_val = row[config['cols']['booth']]
            booth_num, is_aux = clean_booth_name(booth_val)
        except:
            continue
        
        if booth_num is None:
            continue
            
        # Helper to get vote variants
        def get_vote_variants(col_idx):
            try:
                raw_val = row[col_idx]
                s = str(raw_val).strip()
                if not s or s.lower() in ['nan', 'none', '']:
                     return 0, 0, False
                
                clean_base = s.replace(',', '').replace('-', '')
                try:
                    v_strip = int(float(clean_base.replace('.', '')))
                except:
                    v_strip = 0
                
                try:
                    v_round = round(float(clean_base))
                except:
                    v_round = v_strip
                    
                has_decimal = '.' in s
                return v_strip, v_round, has_decimal
            except (ValueError, KeyError, IndexError):
                return 0, 0, False

        # Get Total First
        if year == 2024:
            # Specific logic for 2024 columns
            term_val = get_vote_variants(13)[0]
            term_val2 = get_vote_variants(14)[0]
            total_valid = max(term_val, term_val2)
        else:
            total_valid = get_vote_variants(config['total_valid_idx'])[0]

        # Get Candidates
        parties = {}
        for p in ['tmc', 'bjp', 'inc', 'cpm']:
            if p in config['cols']:
                 v_strip, v_round, has_dec = get_vote_variants(config['cols'][p])
                 parties[p] = {'strip': v_strip, 'round': v_round, 'has_dec': has_dec}
            else:
                 parties[p] = {'strip': 0, 'round': 0, 'has_dec': False}

        # Logic: Prefer Strip. If Sum > Total, try Round.
        sum_strip = sum(parties[p]['strip'] for p in parties)
        
        final_votes = {}
        if sum_strip <= total_valid:
            final_votes = {p: parties[p]['strip'] for p in parties}
        else:
            final_votes = {}
            for p in parties:
                data = parties[p]
                if data['has_dec'] and data['strip'] > data['round']:
                    final_votes[p] = data['round']
                else:
                    final_votes[p] = data['strip']
            
        tmc = final_votes['tmc']
        bjp = final_votes['bjp']
        inc = final_votes['inc']
        cpm = final_votes['cpm']
        
        sum_major = tmc + bjp + inc + cpm
        others = total_valid - sum_major
        if others < 0:
            others = 0 
            
        records.append({
            'Constituency': constituency, # Added Constituency
            'Year': year,
            'Booth': booth_num,
            'IsAux': is_aux,
            'TMC': tmc,
            'BJP': bjp,
            'CPM': cpm,
            'INC': inc,
            'Others': others,
            'TotalVotes': total_valid
        })
        
    df_clean = pd.DataFrame(records)
    
    # Handle Auxiliary Booths (2021)
    if year == 2021 and not df_clean.empty:
        # Group by Booth to merge A/B parts
        # Include Constituency in groupby to be safe
        df_clean = df_clean.groupby(['Constituency', 'Year', 'Booth']).sum().reset_index()
        df_clean = df_clean.drop(columns=['IsAux'], errors='ignore')
    else:
        df_clean = df_clean.drop(columns=['IsAux'], errors='ignore')
        
    if not df_clean.empty:
        df_clean = df_clean[df_clean['Booth'] > 0]
    
    return df_clean

def main():
    data_dir = "Data"
    if not os.path.exists(data_dir):
        print(f"Data directory '{data_dir}' not found. Please create it and add constituency folders.")
        return

    all_data = []

    # Iterate over constituency folders
    for constituency in os.listdir(data_dir):
        const_path = os.path.join(data_dir, constituency)
        
        # Skip files, only process directories
        if not os.path.isdir(const_path):
            continue
            
        print(f"\nScanning Constituency: {constituency}")
        
        # Process each year
        for year, config in YEAR_CONFIGS.items():
            # Expect standard filename: YYYY.csv
            filename = f"{year}.csv"
            file_path = os.path.join(const_path, filename)
            
            if os.path.exists(file_path):
                try:
                    df = process_file(year, file_path, constituency, config)
                    if not df.empty:
                        all_data.append(df)
                        print(f"  -> Loaded {len(df)} records for {year}.")
                    else:
                         print(f"  -> Warning: {year} file found but no valid records extracted.")
                except Exception as e:
                    print(f"  -> Error processing {year}: {e}")
            else:
                print(f"  -> Missing data for {year}")

    if not all_data:
        print("\nNo data processed. Check if 'Data/<Constituency>/YYYY.csv' files exist.")
        return

    final_df = pd.concat(all_data, ignore_index=True)

    # Calculate Leader and Margin
    def get_winner(row):
        parties = {'TMC': row['TMC'], 'BJP': row['BJP'], 'CPM': row['CPM'], 'INC': row['INC'], 'Others': row['Others']}
        sorted_parties = sorted(parties.items(), key=lambda x: x[1], reverse=True)
        winner, win_votes = sorted_parties[0]
        runner, run_votes = sorted_parties[1]
        margin = win_votes - run_votes
        total = row['TotalVotes']
        margin_pct = (margin / total * 100) if total > 0 else 0
        return pd.Series([winner, margin, margin_pct])

    final_df[['Winner', 'Margin', 'Margin%']] = final_df.apply(get_winner, axis=1)

    # Save
    output_path = "cleaned_election_data.csv"
    final_df.to_csv(output_path, index=False)
    print(f"\nSuccessfully created {output_path}")
    print(f"Total Rows: {len(final_df)}")
    print("Breakdown by Constituency & Year:")
    print(final_df.groupby(['Constituency', 'Year'])['Booth'].count())

if __name__ == "__main__":
    main()

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# Page Config
st.set_page_config(page_title="WB Election Analysis", layout="wide")

# Load Data
@st.cache_data
def load_data():
    df = pd.read_csv("cleaned_election_data.csv")
    return df

# Allow user to clear cache and reload data
if st.sidebar.button("🔄 Reload Data"):
    st.cache_data.clear()
    st.rerun()

try:
    df = load_data()
except FileNotFoundError:
    st.error("Data file not found. Please run process_data.py first.")
    st.stop()

# --- SIDEBAR & CONSTITUENCY SELECTION ---
st.sidebar.title("Configuration")

# 1. Constituency Selector
if 'Constituency' in df.columns:
    constituencies = sorted(df['Constituency'].unique())
    # Try to set default to Champdani if it exists, else first one
    default_ix = constituencies.index('Champdani') if 'Champdani' in constituencies else 0
    selected_constituency = st.sidebar.selectbox("Select Constituency", constituencies, index=default_ix)
    
    # Filter Data Globally
    df = df[df['Constituency'] == selected_constituency].copy()
else:
    st.sidebar.warning("Column 'Constituency' not found in data.")
    selected_constituency = "Unknown"

# Title
st.title(f"🗳️ {selected_constituency} Election Analysis")
st.markdown("Insights and Strategy for **2026 Assembly Election**")

# 2. Year Selector
st.sidebar.divider()
st.sidebar.header("Filter Options")
years = sorted(df['Year'].unique())
if not years:
    st.error(f"No data found for constituency: {selected_constituency}")
    st.stop()

selected_year = st.sidebar.selectbox("Select Year for Detailed View", years, index=len(years)-1)

# --- SWING ANALYSIS ---
st.sidebar.markdown("---")
st.sidebar.header("🎯 Swing Simulation (2026 Prediction)")
# Simplified Swing: Select ONE party to gain, and where it comes from.
# Or separate sliders for BJP and TMC.
# If BJP gains +5%, where does it come from? Usually proportional from others.
swing_bjp = st.sidebar.slider("Swing for BJP (%)", -20.0, 20.0, 0.0, 0.5)
swing_tmc = st.sidebar.slider("Swing for TMC (%)", -20.0, 20.0, 0.0, 0.5)

# --- DATA PREP FOR DISPLAY ---
# Filter by year for the main view
df_year = df[df['Year'] == selected_year].copy()

def apply_swing(row, swing_b, swing_t):
    total = row['TotalVotes']
    if total <= 0: return row
    
    # Calculate current votes
    current_bjp = row['BJP']
    current_tmc = row['TMC']
    current_others = row['TotalVotes'] - (current_bjp + current_tmc) # CPM + INC + Others
    
    # Calculate Gain/Loss in VOTES
    bjp_change = (swing_b / 100) * total
    tmc_change = (swing_t / 100) * total
    
    # New provisional totals
    new_bjp = max(0, current_bjp + bjp_change)
    new_tmc = max(0, current_tmc + tmc_change)
    
    # Calculate Total Change needed from "Others" to balance
    # Total Votes should ideally stay constant.
    # Change in BJP + Change in TMC + Change in Others = 0
    # Change in Others = - (bjp_change + tmc_change)
    
    needed_from_others = - ( (new_bjp - current_bjp) + (new_tmc - current_tmc) )
    
    # Apply to others
    new_others = current_others + needed_from_others
    
    # If others go negative (impossible), we must cap it and adjust the gains proportionally?
    # For simplicity, we just cap others at 0. 
    # This might slightly change total votes, but keeps it physically possible.
    if new_others < 0:
        new_others = 0
    
    # We don't need to return new_others, just BJP and TMC for the columns.
    # But wait, if we are doing zero sum, we assume valid votes count is constant.
    return pd.Series([new_bjp, new_tmc])

if swing_bjp != 0 or swing_tmc != 0:
    st.info(f"Applying Swing: BJP {swing_bjp:+}% | TMC {swing_tmc:+}% (Zero Sum from Others)")
    df_year[['BJP_Adj', 'TMC_Adj']] = df_year.apply(
        lambda x: apply_swing(x, swing_bjp, swing_tmc), axis=1
    )
    # Recalculate Winner
    def get_new_winner(row):
        parties = {
            'TMC': row['TMC_Adj'], 
            'BJP': row['BJP_Adj'], 
            # We treat CPM/INC/Others as the pool that absorbed/gave votes. 
            # Since we didn't calculate them explicitly column-wise, we assume they are the remainder.
            'Others_Combined': row['TotalVotes'] - (row['TMC_Adj'] + row['BJP_Adj']) 
        }
        sorted_p = sorted(parties.items(), key=lambda x: x[1], reverse=True)
        return sorted_p[0][0], sorted_p[0][1] - sorted_p[1][1] # Winner, Margin
        
    df_year[['Winner', 'Margin']] = df_year.apply(get_new_winner, axis=1, result_type='expand')
else:
    df_year['BJP_Adj'] = df_year['BJP']
    df_year['TMC_Adj'] = df_year['TMC']


# --- KPIS ---
# Get previous election data for Delta
prev_year = None
sorted_years = sorted(df['Year'].unique())
curr_idx = sorted_years.index(selected_year)
if curr_idx > 0:
    prev_year = sorted_years[curr_idx - 1]

col1, col2, col3, col4 = st.columns(4)
total_votes = df_year['TotalVotes'].sum()
bjp_votes = df_year['BJP_Adj'].sum()
tmc_votes = df_year['TMC_Adj'].sum()
lead = bjp_votes - tmc_votes

# Calculate Deltas
delta_bjp = ""
delta_tmc = ""
delta_total = ""
if prev_year:
    df_prev = df[df['Year'] == prev_year]
    total_prev = df_prev['TotalVotes'].sum()
    bjp_prev = df_prev['BJP'].sum()
    tmc_prev = df_prev['TMC'].sum()
    
    bjp_share_curr = bjp_votes / total_votes * 100
    bjp_share_prev = bjp_prev / total_prev * 100
    delta_bjp_val = bjp_share_curr - bjp_share_prev
    delta_bjp = f"{delta_bjp_val:+.1f}% vs {prev_year}"
    
    tmc_share_curr = tmc_votes / total_votes * 100
    tmc_share_prev = tmc_prev / total_prev * 100
    delta_tmc_val = tmc_share_curr - tmc_share_prev
    delta_tmc = f"{delta_tmc_val:+.1f}% vs {prev_year}"
    
    # Calculate Total Votes Growth
    total_growth_val = (total_votes - total_prev) / total_prev * 100 if total_prev > 0 else 0
    delta_total = f"{total_growth_val:+.1f}% vs {prev_year}"

col1.metric("Total Votes", f"{total_votes:,.0f}", delta=delta_total)
col2.metric("BJP Votes (Proj)", f"{bjp_votes:,.0f}", delta=delta_bjp)
col3.metric("TMC Votes (Proj)", f"{tmc_votes:,.0f}", delta=delta_tmc)
col4.metric("Lead (BJP - TMC)", f"{lead:,.0f}", delta_color="normal")


# --- TABS ---
tab1, tab2, tab3 = st.tabs(["📊 Historical Analysis", "🔍 Booth Insights", "🔮 Path to Victory 2026"])

with tab1:
    st.header("Constituency Trends (2016-2024)")
    
    # Aggregated by Year
    # Ensure all required columns exist, fill 0 if missing (e.g. CPM/INC in some years)
    for c in ['TMC', 'BJP', 'CPM', 'INC', 'Others']:
        if c not in df.columns:
            df[c] = 0
            
    yearly_agg = df.groupby('Year')[['TMC', 'BJP', 'CPM', 'INC', 'Others', 'TotalVotes']].sum().reset_index()
    # Calculate Percentages
    for p in ['TMC', 'BJP', 'CPM', 'INC']:
        yearly_agg[f'{p} %'] = yearly_agg[p] / yearly_agg['TotalVotes'] * 100
        
    # Line Char
    fig_trend = px.line(yearly_agg, x='Year', y=['TMC %', 'BJP %', 'CPM %', 'INC %'], markers=True,
                        title="Party Vote Share Over Time (%)",
                        color_discrete_map={"TMC %": "green", "BJP %": "orange", "CPM %": "red", "INC %": "blue"})
    st.plotly_chart(fig_trend, use_container_width=True)
    
    # Add Year-over-Year Gain/Loss text
    st.subheader("Vote Share Change Matrix")
    change_matrix = yearly_agg.set_index('Year')[['TMC %', 'BJP %', 'CPM %', 'INC %']].diff().round(1)
    st.dataframe(change_matrix.style.format("{:+.1f}").background_gradient(cmap='RdYlGn', vmin=-10, vmax=10))

    st.subheader("Booth-wise Vote Comparison")
    # Show only for selected year as requested
    df_scatter_year = df[df['Year'] == selected_year].copy()
    df_scatter_year['RawMargin'] = df_scatter_year['BJP'] - df_scatter_year['TMC']
    df_scatter_year['WinnerColor'] = df_scatter_year['RawMargin'].apply(lambda x: 'orange' if x > 0 else 'green')
    
    fig_scatter = px.bar(df_scatter_year, x='Booth', y='RawMargin', color='WinnerColor',
                         height=600, # Taller as requested
                         title=f"Margin (Positive=BJP, Negative=TMC) per Booth in {selected_year}",
                         color_discrete_map={'orange': 'orange', 'green': 'green'})
    fig_scatter.update_layout(xaxis_title="Booth Number", yaxis_title="Vote Margin")
    # Dynamic range based on max booth number
    max_booth = df_scatter_year['Booth'].max() if not df_scatter_year.empty else 300
    fig_scatter.update_xaxes(range=[0, max_booth + 10]) 
    
    # Config for better zoom/pan experience
    chart_config = {
        'scrollZoom': True,
        'displayModeBar': True,
        'modeBarButtonsIfNeeded': ['pan2d', 'zoomIn2d', 'zoomOut2d', 'autoScale2d', 'resetScale2d']
    }
    st.plotly_chart(fig_scatter, use_container_width=True, config=chart_config)


with tab2:
    st.header(f"Booth Details ({selected_year})")
    
    # NEW CHART: Lead Distribution
    st.subheader("Lead Distribution Analysis")
    lead_dist_df = df_year.copy()
    # Use Adjusted columns to reflect Swing Simulation
    lead_dist_df['Lead'] = lead_dist_df['BJP_Adj'] - lead_dist_df['TMC_Adj']
    
    # Sorting & Metric Options
    c1, c2 = st.columns(2)
    sort_option = c1.radio("Sort Chart By:", ["Booth Number", "Highest BJP Lead", "Highest TMC Lead", "Highest 3rd Party Vote"], horizontal=True)
    lead_metric = c2.radio("Lead Metric:", ["Vote Count", "Percentage (%)"], horizontal=True)
    
    # Calculate Lead based on metric
    if lead_metric == "Percentage (%)":
        # Avoid division by zero
        lead_dist_df['Lead'] = (lead_dist_df['BJP_Adj'] - lead_dist_df['TMC_Adj']) / lead_dist_df['TotalVotes'] * 100
        y_axis_label = "Lead Margin (%)"
        hover_template = "Booth %{x}<br>Lead: %{y:.1f}%"
    else:
        lead_dist_df['Lead'] = lead_dist_df['BJP_Adj'] - lead_dist_df['TMC_Adj']
        y_axis_label = "Lead Margin (Votes)"
        hover_template = "Booth %{x}<br>Lead: %{y:.0f} Votes"

    # RESTORED SORTING LOGIC
    if sort_option == "Highest BJP Lead":
        lead_dist_df = lead_dist_df.sort_values('Lead', ascending=False)
    elif sort_option == "Highest TMC Lead":
        lead_dist_df = lead_dist_df.sort_values('Lead', ascending=True)
    elif sort_option == "Highest 3rd Party Vote":
        # Calculate 3rd Party Sum for sorting
        c3_cols = [c for c in ['CPM', 'INC'] if c in lead_dist_df.columns]
        
        if c3_cols:
            raw_sum = lead_dist_df[c3_cols].sum(axis=1)
            if lead_metric == "Percentage (%)":
                 lead_dist_df['Total3rd'] = (raw_sum / lead_dist_df['TotalVotes']) * 100
            else:
                 lead_dist_df['Total3rd'] = raw_sum
        else:
             lead_dist_df['Total3rd'] = 0
             
        lead_dist_df = lead_dist_df.sort_values('Total3rd', ascending=False)
    else:
        lead_dist_df = lead_dist_df.sort_values('Booth', ascending=True)

    # CRITICAL: For Lead-based sorting, we MUST treat Booths as Strings (Categories).
    # Otherwise Plotly forces them back to numerical 1,2,3 order on the shared axis.
    if sort_option != "Booth Number":
        lead_dist_df['Booth'] = lead_dist_df['Booth'].astype(str)

    lead_dist_df['Color'] = lead_dist_df['Lead'].apply(lambda x: 'orange' if x > 0 else 'green')

    from plotly.subplots import make_subplots
    import plotly.graph_objects as go
    
    # Linked Subplots
    # Row 1: Lead
    # Row 2: 3rd Party (if available) - height ratio 0.7 : 0.3
    
    # Check 3rd party availability first
    cols_3rd = []
    if 'CPM' in df_year.columns: cols_3rd.append('CPM')
    if 'INC' in df_year.columns: cols_3rd.append('INC')
    has_3rd_party = False
    if cols_3rd and df_year[cols_3rd].sum().sum() > 0:
        has_3rd_party = True
        
    if has_3rd_party:
        fig_linked = make_subplots(rows=2, cols=1, shared_xaxes=True, 
                                   vertical_spacing=0.1, 
                                   row_heights=[0.7, 0.3],
                                   subplot_titles=(f"Lead Distribution ({lead_metric})", "3rd Party Performance (CPM & INC)"))
    else:
         fig_linked = make_subplots(rows=1, cols=1, subplot_titles=(f"Lead Distribution ({lead_metric})",))

    # Trace 1: Lead Bar
    # We use GraphObjects for subplots
    # Color logic needs to be manual list or marker color array
    colors = ['orange' if x > 0 else 'green' for x in lead_dist_df['Lead']]
    
    fig_linked.add_trace(
        go.Bar(
            x=lead_dist_df['Booth'], 
            y=lead_dist_df['Lead'],
            marker_color=colors,
            name='Lead',
            hovertemplate=hover_template
        ),
        row=1, col=1
    )
    
    # Trace 2: 3rd Party (if valid)
    if has_3rd_party:
        # Re-index to match the exact order of the Lead chart
        temp_df = df_year.copy()
        temp_df['Booth'] = temp_df['Booth'].astype(str)
        
        # Use merge-based approach to handle duplicate booth numbers safely
        booth_order_df = pd.DataFrame({'Booth': [str(b) for b in lead_dist_df['Booth'].tolist()], '_sort_order': range(len(lead_dist_df))})
        temp_df = temp_df.merge(booth_order_df, on='Booth', how='inner')
        temp_df = temp_df.sort_values('_sort_order').drop(columns=['_sort_order'])
        
        for party, color in [('CPM', 'red'), ('INC', 'blue')]:
            if party in cols_3rd:
                 # Metric Logic for 3rd Party
                 y_val = temp_df[party]
                 if lead_metric == "Percentage (%)":
                     # Calculate % share
                     y_val = (temp_df[party] / temp_df['TotalVotes']) * 100
                     hover_temp = f"Booth %{{x}}<br>{party}: %{{y:.1f}}%"
                     y_label_3rd = "Vote Share (%)"
                 else:
                     y_val = temp_df[party]
                     hover_temp = f"Booth %{{x}}<br>{party}: %{{y:.0f}} Votes"

                 fig_linked.add_trace(
                    go.Bar(
                        x=temp_df['Booth'], 
                        y=y_val,
                        marker_color=color,
                        name=party,
                        showlegend=True,
                        hovertemplate=hover_temp
                    ),
                    row=2, col=1
                )

    # Layout Updates
    fig_linked.update_yaxes(title_text=y_axis_label, row=1, col=1)
    if has_3rd_party:
        # Dynamic Y-axis label for 3rd party
        y_label_3rd = "Vote Share (%)" if lead_metric == "Percentage (%)" else "Votes"
        fig_linked.update_yaxes(title_text=y_label_3rd, row=2, col=1)
    
    # X-Axis Logic (Applied to the shared axis, usually the bottom one)
    if sort_option == "Booth Number":
         fig_linked.update_xaxes(type='linear', tickmode='linear', dtick=1)
    else:
         # CRITICAL FIX: Convert category array to string to force strict categorical ordering.
         for trace in fig_linked.data:
             trace.x = [str(x) for x in trace.x]
             
         fig_linked.update_xaxes(type='category', categoryorder='array', categoryarray=[str(x) for x in lead_dist_df['Booth']])
         
    fig_linked.update_layout(dragmode='zoom', height=700, showlegend=True) # Taller height for subplots
    
    st.plotly_chart(fig_linked, use_container_width=True, config=chart_config)

    
    # Filters
    st.divider()
    filter_col1, filter_col2 = st.columns(2)
    min_margin = filter_col1.number_input("Min Margin (Votes)", 0, 1000, 0)
    winner_filter = filter_col2.multiselect("Filter by Winner", df_year['Winner'].unique(), default=df_year['Winner'].unique())
    
    st.subheader("Comprehensive Booth Data")
    
    # Table Controls
    t_col1, t_col2 = st.columns([1, 2])
    with t_col1:
        table_sort = st.radio("Sort Table By:", ["Booth Number", "Total Votes (Desc)", "Total Votes (Asc)"], key="table_sort")
        
    filtered_view = df_year[
        (df_year['Margin'] >= min_margin) & 
        (df_year['Winner'].isin(winner_filter))
    ].copy()
    
    # Apply Sort
    if table_sort == "Total Votes (Desc)":
         filtered_view = filtered_view.sort_values('TotalVotes', ascending=False)
    elif table_sort == "Total Votes (Asc)":
         filtered_view = filtered_view.sort_values('TotalVotes', ascending=True)
    else:
         filtered_view = filtered_view.sort_values('Booth', ascending=True)

    # Columns to display (Clean View)
    # Ensure relevant vote columns are there. 
    disp_cols = ['Booth', 'TMC', 'BJP', 'CPM', 'INC', 'Others', 'TotalVotes', 'Winner', 'Margin', 'Margin%']
    # Filter to only existing columns (CPM/INC might not exist in all years)
    final_cols = [c for c in disp_cols if c in filtered_view.columns]
    
    st.dataframe(
        filtered_view[final_cols].style.format({
            'Margin%': '{:.1f}%', 
            'TotalVotes': '{:.0f}',
            'Margin': '{:.0f}'
        }), 
        use_container_width=True, 
        hide_index=True
    )
    
    # Detail on specific booth
    st.subheader("Deep Dive: Specific Booth")
    # Sort booths numerically
    sorted_booths = sorted(df['Booth'].unique())
    if sorted_booths:
        s_booth = st.selectbox("Select Booth Number", sorted_booths)
        
        # Use global DF filtered by constituency, but not by year!
        booth_hist = df[df['Booth'] == s_booth].copy()
        booth_hist_melt = booth_hist.melt(id_vars=['Year'], value_vars=['TMC', 'BJP', 'CPM', 'INC'], 
                                          var_name='Party', value_name='Votes')
        
        fig_booth = px.bar(booth_hist_melt, x='Year', y='Votes', color='Party', barmode='group',
                           title=f"Voting Pattern in Booth {s_booth}",
                           color_discrete_map={"TMC": "green", "BJP": "orange", "CPM": "red", "INC": "blue"})
        st.plotly_chart(fig_booth, use_container_width=True)


with tab3:
    st.header(f"Path to Victory ({selected_year} Analysis)")
    
    # Logic for Insights based on selected year (dynamic)
    data_strategy = df[df['Year'] == selected_year].copy()
    
    if not data_strategy.empty:
        # Calculate basic metrics
        data_strategy['LeadMargin'] = data_strategy['BJP'] - data_strategy['TMC'] # Positive = BJP Lead, Negative = TMC Lead
        data_strategy['TotalVotes'] = data_strategy['TotalVotes'].replace(0, 1) # Avoid div by zero
        data_strategy['MarginPct'] = (data_strategy['LeadMargin'].abs() / data_strategy['TotalVotes']) * 100
        
        # 1. Offensive Booths (Target): Opposition leads by < 5%
        offensive_booths = data_strategy[
            (data_strategy['LeadMargin'] < 0) & 
            (data_strategy['MarginPct'] < 5)
        ]
        
        # 2. Defensive Booths (Risk): BJP leads by < 5%
        defensive_booths = data_strategy[
            (data_strategy['LeadMargin'] > 0) & 
            (data_strategy['MarginPct'] < 5)
        ]
        
        # 3. Strongholds (Safe): BJP Lead > 15%
        strongholds = data_strategy[
            (data_strategy['LeadMargin'] > 0) &
            (data_strategy['MarginPct'] > 15)
        ]
        
        col_i1, col_i2 = st.columns(2)
        
        with col_i1:
            st.error(f"🛡️ Defensive Booths (Risk): {len(defensive_booths)}")
            st.caption("BJP leads by < 5%. High risk of flipping.")
            with st.expander("View Defensive Booths"):
                st.dataframe(defensive_booths[['Booth', 'BJP', 'TMC', 'MarginPct', 'LeadMargin']].sort_values('MarginPct'), hide_index=True)

        with col_i2:
            st.warning(f"⚔️ Offensive Booths (Targets): {len(offensive_booths)}")
            st.caption("Opposition leads by < 5%. Prime targets.")
            with st.expander("View Offensive Booths"):
                st.dataframe(offensive_booths[['Booth', 'BJP', 'TMC', 'MarginPct', 'LeadMargin']].sort_values('MarginPct'), hide_index=True)
                
        st.markdown("---")
        
        col_i3, col_i4 = st.columns(2)
        with col_i3:
            st.success(f"🏰 Strongholds (Safe): {len(strongholds)}")
            st.caption("BJP leads by > 15%. Base to consolidate.")
            with st.expander("View Strongholds"):
                st.dataframe(strongholds[['Booth', 'BJP', 'TMC', 'MarginPct']].sort_values('MarginPct', ascending=False), hide_index=True)

        
        st.subheader("Strategy Recommendation")
        # Using simple markdown with f-string pre-calculation to avoid bracket issues
        st.markdown(f"""
    **Defensive Action:** These **{len(defensive_booths)}** booths are at immediate risk. Small swings will lose these. Prioritize heavy ground work here to Protect the Lead.

    **Offensive Action:** These **{len(offensive_booths)}** booths are within 5% reach. A small swing (visit from candidate, local issue resolution) can flip these.

    **Consolidate:** Ensure high turnout in the **{len(strongholds)}** Strongholds.
    """)
    else:
        st.warning("No data available for strategy analysis.")
        
    st.divider()
    
    # --- HISTORICAL BJP WINS FEATURE ---
    st.subheader("Historical BJP Wins (All Years)")
    
    # Filter global df for the selected constituency (already done at top of app: 'df' variable)
    # Find all instances where BJP won
    bjp_wins = df[df['Winner'] == 'BJP'].copy()
    
    if not bjp_wins.empty:
        # Group by Booth to get the list of years BJP won that booth
        bjp_win_summary = bjp_wins.groupby('Booth')['Year'].apply(lambda x: ', '.join(map(str, sorted(list(x))))).reset_index()
        bjp_win_summary.columns = ['Booth', 'Years Won']
        
        # Count total times won
        win_counts = bjp_wins.groupby('Booth').size().reset_index(name='Total Times Won')
        bjp_win_summary = bjp_win_summary.merge(win_counts, on='Booth')
        
        # Sort by most times won, then booth number
        bjp_win_summary = bjp_win_summary.sort_values(['Total Times Won', 'Booth'], ascending=[False, True])
        
        total_unique_booths = len(bjp_win_summary)
        
        st.info(f"🏆 BJP has won in **{total_unique_booths}** distinct booths at least once across all recorded years.")
        
        with st.expander("View All Historical BJP Wins", expanded=True):
            st.dataframe(bjp_win_summary, use_container_width=True, hide_index=True)
    else:
        st.info("No historical data found where BJP was the winner for this constituency.")


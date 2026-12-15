"""
Names:       Ella Carney, Lauren Shaffer, Caroline Felser, Eric Sidlauskas (Group 6)
Section:     CS230-4
Dataset:     Manhattan Coffee Shop Violations (NYC Restaurant Inspections)
Source:      NYC Department of Health: Restaurant Inspection Results
App URL:     https://manhattan-coffee-shops.streamlit.app/
LLM(s) used: Claude (ADD any other AI tools the group used)
References:  (ADD any websites or documentation the group used)

Description:
A store finder for people in Manhattan looking for a coffee shop to try.
The user can find coffee shops in a ZIP code with a chosen health
inspection grade, look up the violations a shop has received, and see
which shops scored in a chosen range during the past year.
"""

import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt 
import pydeck as pdk 

# [ai_rewrite]
# simplified the title 
st.set_page_config(
    page_title="Manhattan Coffee Shop Explorer",
    page_icon="☕",
    layout="wide"
)

df = pd.read_csv("manhattan_coffee_shop_violations.csv")

# [str_clean]
# clean the messy text columns (shop names and street names) with string methods. 
raw_text_df = df[["dba", "street"]].copy()

for column in ["dba", "street"]:
    df[column] =(
        df[column]
        .str.strip() # remove space
        .str.split() # spilt
        .str.join(' ') # join with single spaces
        .str.title() #capitalize 
    )

# Convert inspection dates to datetime
df["inspection_date"] = pd.to_datetime(
    df["inspection_date"], errors="coerce"
)

# Convert ZIP codes to integers while preserving missing values
df["zipcode"] = df["zipcode"].astype("Int64")

# Replace zero coordinates with missing values
df["latitude"] = df["latitude"].replace(0, float("nan"))
df["longitude"] = df["longitude"].replace(0, float("nan"))

# Preserve individual violation records
violations_df = df.copy()

# Create one record per coffee shop
shops_df = df.groupby("camis", as_index=False).first()

# Replace missing grades after grouping
shops_df["grade"] = shops_df["grade"].fillna("Not Available")

# Create a DataFrame for the map
map_df = shops_df.dropna(
    subset=["latitude", "longitude"]
).copy()

# Create Streamlit 
st.title("Manhattan Coffee Shop Explorer")

st.write(
    "Explore Manhattan coffee shops based on health "
    "inspection grades, violations, and scores."
)

col1, col2 = st.columns(2)

with col1:
    st.metric("Total Coffee Shops", len(shops_df))

with col2:
    st.metric("Mappable Coffee Shops", len(map_df))

st.subheader("Coffee Shop Finder")

st.write(
    "Find coffee shops in Manhattan based on "
    "ZIP code and health inspection grade."
)

# QUESTION 1
# coffee shop finder 
# multi-select option for each zip code
zip_options = sorted(shops_df["zipcode"].dropna().unique())

# [list_comp]
# This creates the list to create the drop down for the zip codes.  
# drop down options
grade_options = sorted(shops_df["grade"].unique())

input_col1, input_col2 = st.columns(2)

with input_col1:
    selected_zips = st.multiselect(
        "Select ZIP code(s)",
        options=zip_options,
        default=[zip_options[0]]
    )

with input_col2:
    selected_grade = st.selectbox(
        "Select a health inspection grade",
        options=grade_options,
        index=grade_options.index("A") if "A" in grade_options else 0
    )

# filter and output

matches_df = shops_df[
    shops_df["zipcode"].isin(selected_zips)
    & (shops_df["grade"] == selected_grade)
]

matches_map_df = matches_df.dropna(subset=["latitude", "longitude"])

if not selected_zips:
    st.info("Select at least one ZIP code to see matching coffee shops.")
elif matches_df.empty:
    st.warning(
        f"No coffee shops in the selected ZIP code(s) have a grade of "
        f"{selected_grade}."
    )
else:
    zip_text = ", ".join(str(z) for z in selected_zips)
    st.subheader(
        f"Coffee shops in {zip_text} with a grade of {selected_grade}"
    )
    st.write(
        f"{len(matches_df)} matching shop(s); "
        f"{len(matches_map_df)} can be shown on the map."
    )


    # Create a customized coffee shop map
    if matches_map_df.empty:
        st.info("Matching shops do not have available map coordinates.")

    else:
        layer = pdk.Layer(
            "ScatterplotLayer",
            data=matches_map_df,
            get_position="[longitude, latitude]",
            get_fill_color=[139, 69, 19, 200],
            get_radius=60,
            pickable=True
        )

        view_state = pdk.ViewState(
            latitude=matches_map_df["latitude"].mean(),
            longitude=matches_map_df["longitude"].mean(),
            zoom=12,
            pitch=0
        )

        tooltip = {
            "html": "<b>{dba}</b><br>Street: {street}<br>Grade: {grade}",
            "style": {
                "backgroundColor": "saddlebrown",
                "color": "white"
            }
        }

        st.pydeck_chart(
            pdk.Deck(
                layers=[layer],
                initial_view_state=view_state,
                tooltip=tooltip
            )
        )

    with st.expander("See the matching shops as a table"):
        st.dataframe(
            matches_df[["dba", "street", "zipcode", "grade", "score"]]
            .rename(columns={
                "dba": "Shop",
                "street": "Street",
                "zipcode": "ZIP",
                "grade": "Grade",
                "score": "Latest Score"
            }),
            hide_index=True
        )



# QUESTION 2
st.divider()

st.subheader("Health Violations")

st.write(
    "Enter a coffee shop's CAMIS number to see "
    "the health violations it has received."
)

# Let the user enter a CAMIS number
camis_input = st.text_input("Enter CAMIS Number")

# ADD SKILL TAG HERE (replace this line, do not add a new one)
# check what the user typed before searching for it
# a CAMIS number has to be a whole number above zero
camis_is_valid = False

if camis_input:
    try:
        # int() gives a ValueError if the text is not a whole number
        camis_number = int(camis_input.strip())

        if camis_number <= 0:
            st.error("A CAMIS number must be greater than zero.")
        else:
            camis_is_valid = True

    except ValueError:
        st.error(
            "A CAMIS number uses digits only, for example 40715360. "
            "Please try again."
        )

# only search when the input passed the check
if camis_is_valid:
    # Find all violation records for the selected coffee shop
    coffee_shop_violations = violations_df[
        violations_df["camis"].astype(str) == camis_input.strip()
    ].copy()

    # Check whether the coffee shop was found
    if coffee_shop_violations.empty:
        st.warning("No violations found for this CAMIS number.")

    else:
        # Count how many times each violation occurred
        violation_counts = (
            coffee_shop_violations["violation_description"]
            .dropna()
            .value_counts()
        )

        # Display the bar chart
        if violation_counts.empty:
            st.warning("No violation descriptions are available.")

        else:
            st.write("Number of times each health violation occurred:")

            # Create a customized horizontal bar chart
            fig, ax = plt.subplots(figsize=(10, 5))

            ax.barh(
            violation_counts.index,
            violation_counts.values,
            color="saddlebrown",
            edgecolor="black"
            )

            ax.set_title("Health Violations by Coffee Shop", fontsize=14)
            ax.set_xlabel("Number of Violations")
            ax.set_ylabel("Violation Description")

            # Display the most frequent violation at the top
            ax.invert_yaxis()

            # Display the count next to each bar
            for container in ax.containers:
                ax.bar_label(container, padding=3)

            ax.set_xlim(0, violation_counts.max() + 1)

            plt.tight_layout()
            st.pyplot(fig)
            plt.close(fig)


# QUESTION 3 
st.divider()
st.subheader("Inspection Scores in the Past Year")

st.write(
    "Pick a score range to see which coffee shops landed in it "
    "during the past year. Lower scores are better: every "
    "violation an inspector finds adds points."
)

# The dataset has one row per violation, so one inspection can
# show up on several rows. Keep one row per shop per inspection
# and drop inspections that never got a score.
inspections_df = violations_df.dropna(subset=["score"])
inspections_df = inspections_df.drop_duplicates(
    subset=["camis", "inspection_date"]
)

# "Past year" = the 12 months before the newest inspection in the file
latest_date = inspections_df["inspection_date"].max()
one_year_ago = latest_date - pd.DateOffset(years=1)
past_year_df = inspections_df[
    inspections_df["inspection_date"] >= one_year_ago
]
# [dict_driven]
# dictionary created to hold scores and color for the choice 
# Each dropdown choice is tied to its lowest score, highest score,
# and the color used for it on the chart
score_ranges = {
    "0 to 13 points (A range)": {"low": 0, "high": 13, "color": "seagreen"},
    "14 to 27 points (B range)": {"low": 14, "high": 27, "color": "goldenrod"},
    "28 or more points (C range)": {"low": 28, "high": 1000, "color": "firebrick"},
}

chosen_range = st.selectbox("Score range", list(score_ranges.keys()))
low = score_ranges[chosen_range]["low"]
high = score_ranges[chosen_range]["high"]
color = score_ranges[chosen_range]["color"]

# Two conditions joined with AND: score is at least low and at most high
matching_df = past_year_df[
    (past_year_df["score"] >= low) & (past_year_df["score"] <= high)
]
matching_df = matching_df.sort_values("score")

# [manual_cal]
# adds the scores, count, find average
if len(matching_df) == 0:
    st.warning("No coffee shops scored in this range in the past year.")
else:
    # Average score worked out by hand with a loop
    total = 0
    count = 0
    for score in matching_df["score"]:
        total = total + score
        count = count + 1
    manual_average = total / count

    # The same average from pandas, to check the loop
    pandas_average = matching_df["score"].mean()

    m1, m2, m3 = st.columns(3)
    m1.metric("Shops in this range", len(matching_df))
    m2.metric("Average score (my loop)", round(manual_average, 2))
    m3.metric("Average score (pandas .mean())", round(pandas_average, 2))

    st.caption(
        "Past year covers "
        + one_year_ago.strftime("%b %d, %Y")
        + " to "
        + latest_date.strftime("%b %d, %Y")
        + ", the 12 months before the newest inspection in the data."
    )

    # Histogram of every past-year score, with the chosen range colored in
    fig, ax = plt.subplots(figsize=(9, 4))
    bins = range(0, 72, 2)
    capped_scores = past_year_df["score"].clip(upper=69)
    capped_matching = matching_df["score"].clip(upper=69)
    ax.hist(capped_scores, bins=bins, color="lightgray",
            label="All shops inspected in the past year")
    ax.hist(capped_matching, bins=bins, color=color, label=chosen_range)
    ax.set_title("Inspection Scores of Manhattan Coffee Shops, Past Year")
    ax.set_xlabel("Inspection score in points (lower is better; 68+ grouped in last bar)")
    ax.set_ylabel("Number of coffee shops")
    ax.legend()
    st.pyplot(fig)

    st.write("Coffee shops in this range, best score first:")
    table_df = matching_df[
        ["dba", "building", "street", "zipcode", "inspection_date", "score"]
    ].copy()
    table_df["inspection_date"] = table_df["inspection_date"].dt.strftime("%Y-%m-%d")
    table_df.columns = [
        "Coffee shop", "Building", "Street", "ZIP code",
        "Inspection date", "Score"
    ]
    st.dataframe(table_df, hide_index=True)


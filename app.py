import pandas as pd
import dash
from dash import html, dcc, dash_table
import plotly.express as px

# Load data
df = pd.read_csv("data/debt.csv")

# Initialize Dash app
app = dash.Dash(__name__)
app.title = "France Public Debt Dashboard"

# Line chart
fig = px.line(df, x="year", y="debt_in_billions", title="French Public Debt Over Time (in € Billions)")

# Layout
app.layout = html.Div([
    html.H1("💰 French Public Debt Dashboard", style={"textAlign": "center"}),
    dcc.Graph(figure=fig),
    html.H2("📊 Raw Data", style={"marginTop": "40px"}),
    dash_table.DataTable(
        data=df.to_dict('records'),
        columns=[{"name": i, "id": i} for i in df.columns],
        style_table={"overflowX": "auto"},
        style_cell={"padding": "10px"},
        style_header={"backgroundColor": "lightgrey", "fontWeight": "bold"},
    )
])

if __name__ == "__main__":
    app.run(debug=True)


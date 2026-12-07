# CineCluster

Streamlit app for clustering Netflix movies and TV shows (TF-IDF, Truncated SVD, K-Means, BIRCH).

## Folder layout

```
cinecluster/
├── app.py
├── requirements.txt
├── NETFLIX MOVIES AND TV SHOWS CLUSTERING.csv   <- you add this
├── .streamlit/
│   └── config.toml
├── .gitignore
└── README.md
```

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Deploy on Streamlit Community Cloud

1. Put all files (including the CSV) in a GitHub repo.
2. Go to https://share.streamlit.io, click "Create app", pick the repo, branch and `app.py`.
3. In Advanced settings, choose Python 3.11 or 3.12.
4. Deploy.

If you don't commit the CSV, the app still works: users upload it from the sidebar.

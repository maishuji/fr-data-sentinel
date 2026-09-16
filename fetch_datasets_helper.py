import requests
import os

urls = {
    "resident_id": [
        # From https://www.data.gouv.fr/datasets/titres-de-sejour-publication-du-27-juin-2024/
        ["admission_motif_juin_2024", "https://www.data.gouv.fr/api/1/datasets/r/c94fe165-fdc3-4dbe-b2ab-698f60daf574"], # admission par motif juin 2024
        ["admission_titre_juin_2024","https://www.data.gouv.fr/api/1/datasets/r/e931d609-eed1-4845-b7ce-1c57286068cb"], # admission par titre 2024
        ["stock_titres_valides_juin_2024","https://www.data.gouv.fr/api/1/datasets/r/09683b68-0519-44d6-aa0a-30b1cdeab144"], # stock de titres valides 2024
        # From https://www.data.gouv.fr/datasets/les-titres-de-sejour-publication-du-22-juin-2023/
        ["admission_titre_juin_2023","https://www.data.gouv.fr/api/1/datasets/r/f64f6a4b-41e8-4210-b5be-c458f3d051bd"], # titres de séjour 2023
        ["admission_motif_juin_2023","https://www.data.gouv.fr/api/1/datasets/r/d5fde034-3a77-4c31-befa-dff2d73e2831"], # admission par motif 2023
        ["stock_titres_valides_juin_2023","https://www.data.gouv.fr/api/1/datasets/r/87094a83-1d47-4a9e-a50b-511f6be37bb7"], # stock de titres valides 2023
        ["premier_titre_motif_familial_juin_2023","https://www.data.gouv.fr/api/1/datasets/r/d9db777e-773d-430c-a066-f95035db8d3d"], # premier titre motif familial 2023
        ["premier_titre_metropole_juin_2023","https://www.data.gouv.fr/api/1/datasets/r/25cc8a5e-6304-4d6f-9257-64dfb1f77ab6"], # premier titre metropole 2023
    ]
}


DATA_DIR = "data"
os.makedirs(DATA_DIR, exist_ok=True)

def download_datasets():
    """
    Downloads CSV files from a list of [name, URL] entries in `urls["resident_id"]`.

    Each file is saved in the `data/` directory using the provided `name` with a `.csv` extension.
    Skips files that already exist.
    Logs success or failure for each download.
    """
    for name, url in urls["resident_id"]:
        filename = name + ".csv"
        filepath = os.path.join(DATA_DIR, filename)

        if os.path.exists(filepath):
            print(f"✓ Already exists: {filename}")
            continue

        print(f"↓ Downloading: {filename}")
        try:
            response = requests.get(url)
            response.raise_for_status()
            with open(filepath, "wb") as f:
                f.write(response.content)
            print(f"→ Saved to: {filepath}")
        except requests.RequestException as e:
            print(f"✗ Failed to download {filename}: {e}")

# Usage
download_datasets()
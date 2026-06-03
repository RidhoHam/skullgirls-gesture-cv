"""Train a lightweight static gesture classifier from collected landmark CSV."""
from __future__ import annotations

import argparse
import pickle
from pathlib import Path

import pandas as pd
from sklearn.metrics import classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", default="data/static_gestures.csv")
    parser.add_argument("--out", default="models/static_gesture_svc.pkl")
    args = parser.parse_args()

    csv_path = Path(args.csv)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(csv_path, header=None)
    y = df.iloc[:, 0].astype(str)
    X = df.iloc[:, 1:].astype(float)
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

    model = make_pipeline(StandardScaler(), SVC(kernel="rbf", probability=True, class_weight="balanced"))
    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)
    print(classification_report(y_test, y_pred))

    with out_path.open("wb") as f:
        pickle.dump(model, f)
    print(f"Saved model to {out_path}")


if __name__ == "__main__":
    main()

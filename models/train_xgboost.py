import pickle
import os
import numpy as np
from xgboost import XGBClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report
from models.prepare import get_features_and_labels
from config import ALL_TICKERS
from logger import logger

def train(ticker):
    logger.info(f"Training XGBoost for {ticker}...")

    X, y = get_features_and_labels(ticker)
    if X is None or len(X) < 100:
        logger.warning(f"Not enough data for {ticker}")
        return None

    # Split — last 20% is test (time-aware, no shuffle)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, shuffle=False
    )

    # Small on purpose. 200 trees at depth 6 produced 2.7MB per ticker, and a
    # hundred of those is more than a serverless deployment can carry. On this
    # problem the extra capacity was not buying accuracy either - it was
    # fitting noise - so the smaller model costs nothing real and the whole
    # set now ships with the code.
    #
    # use_label_encoder is gone: removed in XGBoost 2.0, and passing it only
    # produced a warning on every single fit.
    model = XGBClassifier(
        n_estimators=60,
        max_depth=4,
        learning_rate=0.08,
        subsample=0.8,
        colsample_bytree=0.8,
        min_child_weight=5,
        eval_metric='mlogloss',
        random_state=42
    )

    model.fit(
        X_train, y_train,
        eval_set=[(X_test, y_test)],
        verbose=False
    )

    # Evaluate
    y_pred    = model.predict(X_test)
    accuracy  = accuracy_score(y_test, y_pred)
    logger.info(f"{ticker} accuracy: {round(accuracy * 100, 2)}%")
    logger.info(f"\n{classification_report(y_test, y_pred, target_names=['HOLD','BUY','SELL'])}")

    # Save in XGBoost's own format rather than pickling the sklearn wrapper.
    # A pickle of XGBClassifier can only be read back where scikit-learn (and
    # therefore scipy) is installed - 150MB of dependencies the serving API
    # would otherwise carry just to call predict. The native format also means
    # loading a model no longer executes arbitrary code.
    os.makedirs("models/saved", exist_ok=True)
    path = f"models/saved/{ticker.replace('.','_').replace('^','')}_xgb.json"
    model.save_model(path)
    logger.info(f"Model saved: {path}")

    return model, accuracy


def train_all(tickers=None):
    """
    Train one model per ticker.

    This used to be STOCKS[:10] with a "start with first 10" note from early
    development, which quietly meant the deployed API had a model for ten of
    the hundred-odd tickers the pipeline ingests and answered "no signal" for
    the rest. The default is now the whole universe the pipeline loads, and
    one ticker blowing up no longer takes the run down with it.
    """
    tickers = tickers or ALL_TICKERS
    results, failed = {}, {}

    for index, ticker in enumerate(tickers, start=1):
        logger.info(f"[{index}/{len(tickers)}] {ticker}")
        try:
            result = train(ticker)
        except Exception as exc:
            logger.error(f"{ticker} failed: {exc}")
            failed[ticker] = str(exc)
            continue
        if result:
            _, accuracy = result
            results[ticker] = round(accuracy * 100, 2)
        else:
            failed[ticker] = "not enough data"

    logger.info(f"=== Training Complete — {len(results)} trained, {len(failed)} skipped ===")
    for ticker, acc in results.items():
        logger.info(f"{ticker}: {acc}%")
    for ticker, reason in failed.items():
        logger.warning(f"{ticker}: {reason}")

    return results


if __name__ == "__main__":
    train_all()
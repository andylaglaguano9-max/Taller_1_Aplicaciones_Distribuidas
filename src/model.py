from pathlib import Path
import numpy as np
import torch
from torch import nn
from sklearn.metrics import accuracy_score, average_precision_score, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.preprocessing import StandardScaler
import joblib


class FraudCNN(nn.Module):
    def __init__(self, features: int):
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv1d(1, 32, 3, padding=1), nn.BatchNorm1d(32), nn.ReLU(), nn.Dropout(.15),
            nn.Conv1d(32, 64, 3, padding=1), nn.ReLU(), nn.AdaptiveAvgPool1d(1),
        )
        self.head = nn.Sequential(nn.Flatten(), nn.Linear(64, 32), nn.ReLU(), nn.Dropout(.2), nn.Linear(32, 1))

    def forward(self, x):
        return self.head(self.net(x))


def train_model(df, epochs=12, seed=42):
    torch.manual_seed(seed)
    x = df[["amount", "hour", "distance_km", "merchant_risk", "velocity_1h", "failed_attempts"]].values.astype("float32")
    y = df.fraud.values.astype("float32")
    scaler = StandardScaler().fit(x)
    xs = scaler.transform(x).astype("float32")
    split = int(len(df) * .8)
    train_x, test_x = xs[:split], xs[split:]
    train_y, test_y = y[:split], y[split:]
    model = FraudCNN(x.shape[1])
    pos_weight = torch.tensor([(len(train_y) - train_y.sum()) / max(train_y.sum(), 1)])
    loss_fn = nn.BCEWithLogitsLoss(pos_weight=pos_weight)
    optim = torch.optim.AdamW(model.parameters(), lr=0.002, weight_decay=1e-4)
    tx = torch.tensor(train_x).unsqueeze(1)
    ty = torch.tensor(train_y).unsqueeze(1)
    model.train()
    for _ in range(epochs):
        optim.zero_grad()
        loss = loss_fn(model(tx), ty)
        loss.backward()
        optim.step()
    model.eval()
    with torch.no_grad():
        probs = torch.sigmoid(model(torch.tensor(test_x).unsqueeze(1))).numpy().ravel()
    metrics = evaluate(test_y, probs)
    return model, scaler, metrics, (test_x, test_y, probs)


def evaluate(y, probs, threshold=.5):
    pred = (probs >= threshold).astype(int)
    return {"accuracy": accuracy_score(y, pred), "precision": precision_score(y, pred, zero_division=0), "recall": recall_score(y, pred, zero_division=0), "f1": f1_score(y, pred, zero_division=0), "roc_auc": roc_auc_score(y, probs), "pr_auc": average_precision_score(y, probs)}


def robustness(model, scaler, x, y, noise=.15):
    rng = np.random.default_rng(7)
    perturbed = x + rng.normal(0, noise, x.shape).astype("float32")
    with torch.no_grad():
        probs = torch.sigmoid(model(torch.tensor(perturbed).unsqueeze(1))).numpy().ravel()
    return evaluate(y, probs)


def save_bundle(model, scaler, directory="artifacts"):
    p = Path(directory); p.mkdir(exist_ok=True)
    torch.save(model.state_dict(), p / "fraud_cnn.pt")
    joblib.dump(scaler, p / "scaler.joblib")

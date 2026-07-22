"""
LSTM drift detector training: binary sequence classifier for detecting dangerous gas concentration drift.
"""
import pathlib
import numpy as np
import torch
import torch.nn as nn

BASE = pathlib.Path(__file__).parent.parent
DATA_PATH = BASE / "data" / "lstm_sequences.npz"
LSTM_PATH = BASE / "models" / "lstm_drift.pt"
SEQ_LEN = 60


class DriftLSTM(nn.Module):
    def __init__(self, input_size=1, hidden=32, layers=2):
        super().__init__()
        self.lstm = nn.LSTM(input_size, hidden, layers, batch_first=True, dropout=0.2)
        self.head  = nn.Sequential(nn.Linear(hidden, 16), nn.ReLU(), nn.Linear(16, 1), nn.Sigmoid())

    def forward(self, x):          # x: (B, SEQ_LEN, 1)
        out, _ = self.lstm(x)
        return self.head(out[:, -1, :])   # last step → scalar drift score


def generate_drift_sequences(n=5000, seq_len=60):
    """
    Generate synthetic sequence data.
    - Class 0: flat/noisy-safe, or downward trend
    - Class 1: dangerous upward drift (Vizag-style multi-hour upward ramp)
    """
    X, y = [], []
    for _ in range(n):
        is_drift = np.random.random() < 0.5
        
        if is_drift:
            # Upward drift (class 1)
            base = np.random.uniform(50, 400)
            trend = np.random.uniform(3, 15)  # upward slope
            noise = np.random.normal(0, 15, seq_len)
            seq = base + trend * np.arange(seq_len) + noise
            y.append(1)
        else:
            # Safe (class 0)
            pattern_type = np.random.choice(["flat", "downward", "noisy"])
            if pattern_type == "flat":
                base = np.random.uniform(50, 400)
                trend = np.random.uniform(-1, 1)
                noise = np.random.normal(0, 10, seq_len)
            elif pattern_type == "downward":
                base = np.random.uniform(200, 600)
                trend = np.random.uniform(-10, -1)
                noise = np.random.normal(0, 15, seq_len)
            else:  # noisy
                base = np.random.uniform(100, 300)
                trend = np.random.uniform(-0.5, 0.5)
                noise = np.random.normal(0, 30, seq_len)
            
            seq = base + trend * np.arange(seq_len) + noise
            y.append(0)
            
        seq = np.clip(seq, 0, 3000)
        X.append(seq)
        
    return np.array(X, dtype=np.float32), np.array(y, dtype=np.float32)


def train_lstm():
    # Generate data if it doesn't exist
    if not DATA_PATH.exists():
        print(f"[Train LSTM] Generating synthetic sequences of length {SEQ_LEN}...")
        X, y = generate_drift_sequences(5000, seq_len=SEQ_LEN)
        DATA_PATH.parent.mkdir(exist_ok=True, parents=True)
        np.savez(DATA_PATH, X=X, y=y)
        print(f"[Train LSTM] Saved synthetic sequences → {DATA_PATH}")
    else:
        print(f"[Train LSTM] Loading synthetic sequences from {DATA_PATH}...")
        data = np.load(DATA_PATH)
        X, y = data["X"], data["y"]

    # Normalize inputs
    mean, std = X.mean(), X.std()
    X_norm = (X - mean) / (std + 1e-8)
    Xt = torch.tensor(X_norm[:, :, None], dtype=torch.float32)
    yt = torch.tensor(y[:, None], dtype=torch.float32)

    # Split into train/validation
    split = int(0.8 * len(Xt))
    Xtr, Xte = Xt[:split], Xt[split:]
    ytr, yte = yt[:split], yt[split:]

    model = DriftLSTM()
    opt = torch.optim.Adam(model.parameters(), lr=1e-3)
    loss_fn = nn.BCELoss()

    print("[Train LSTM] Training started (will run for 30 epochs)...")
    for epoch in range(30):
        model.train()
        perm = torch.randperm(len(Xtr))
        total_loss = 0
        for i in range(0, len(Xtr), 64):
            idx  = perm[i:i+64]
            pred = model(Xtr[idx])
            loss = loss_fn(pred, ytr[idx])
            opt.zero_grad()
            loss.backward()
            opt.step()
            total_loss += loss.item()
            
        if (epoch+1) % 10 == 0:
            model.eval()
            with torch.no_grad():
                pred_val = model(Xte)
                acc = ((pred_val > 0.5).float() == yte).float().mean().item()
            print(f"[Train LSTM] Epoch {epoch+1:2d} | Loss: {total_loss/len(Xtr)*64:.4f} | Val Acc: {acc:.3f}")

    # Save trained model state and normalisation stats
    LSTM_PATH.parent.mkdir(exist_ok=True)
    torch.save({"state": model.state_dict(), "mean": mean, "std": std}, LSTM_PATH)
    print(f"[Train LSTM] Model saved → {LSTM_PATH}")
    return model


if __name__ == "__main__":
    train_lstm()

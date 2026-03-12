"""
PyTorch-based Prediction Model for Match Outcome Processing
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import pandas as pd
import numpy as np

class PSLMatchPredictor(nn.Module):
    """
    Feed-forward neural network for predicting match outcomes.
    Takes embedded stats (historical wins, ELO, expected goals) as input.
    """
    def __init__(self, input_dim: int, hidden_dim: int = 128, output_dim: int = 3):
        # outputs: Home Win, Draw, Away Win probabilities
        super(PSLMatchPredictor, self).__init__()
        self.network = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.BatchNorm1d(hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, output_dim)
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        logits = self.network(x)
        return F.softmax(logits, dim=1)

def run_stats_inference(features_df: pd.DataFrame, model_path: str) -> np.ndarray:
    """
    Process scipy statistical features and run through NN.
    """
    model = PSLMatchPredictor(input_dim=features_df.shape[1])
    try:
        model.load_state_dict(torch.load(model_path, map_location=torch.device('cpu')))
    except FileNotFoundError:
        pass # In a real implementation we would fetch from Azure Blob Storage

    model.eval()
    with torch.no_grad():
        tensor_x = torch.tensor(features_df.values, dtype=torch.float32)
        predictions = model(tensor_x)
        
    return predictions.numpy()

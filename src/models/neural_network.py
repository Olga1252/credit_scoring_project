import torch
from torch import nn


class CreditScoringNN(nn.Module):

    def __init__(self, input_dim: int):
        super().__init__()

        if input_dim <= 0:
            raise ValueError("input_dim must be greater than zero")

        self.network = nn.Sequential(
            nn.Linear(input_dim, 64),
            nn.ReLU(),
            nn.Dropout(p=0.2),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Dropout(p=0.1),
            nn.Linear(32, 1),
        )

    def forward(self, features: torch.Tensor) -> torch.Tensor:
        logits = self.network(features)
        return logits.squeeze(dim=1)

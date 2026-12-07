"""A pre-norm encoder block. Constructing it uses only randomly initialized weights."""

from torch import nn


class EncoderBlock(nn.Module):
    def __init__(self, width=64, heads=4):
        super().__init__()
        self.attn_norm = nn.LayerNorm(width)
        self.attn = nn.MultiheadAttention(width, heads, batch_first=True)
        self.ffn_norm = nn.LayerNorm(width)
        self.ffn = nn.Sequential(nn.Linear(width, width * 4), nn.GELU(), nn.Linear(width * 4, width))

    def forward(self, tokens):
        h = self.attn_norm(tokens)
        attended = self.attn(h, h, h, need_weights=False)[0]
        tokens = tokens + attended
        return tokens + self.ffn(self.ffn_norm(tokens))

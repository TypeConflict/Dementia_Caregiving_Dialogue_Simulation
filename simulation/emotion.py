import random

INITIAL_WEIGHTS = {"Forgetful": .30, "Confused": .30, "Angry": .05,
                   "Disengaged": .20, "Calm": 0.0}
LABELS = {"Forgetful": "健忘", "Confused": "困惑", "Angry": "生氣",
          "Disengaged": "抽離", "Calm": "安穩"}

class EmotionModel:
    """Revised rule: transfer up to 0.1 probability mass to Calm."""
    def __init__(self, seed=None):
        total = sum(INITIAL_WEIGHTS.values())
        self.weights = {k: v / total for k, v in INITIAL_WEIGHTS.items()}
        self.rng = random.Random(seed)

    def sample(self):
        return self.rng.choices(list(self.weights), weights=list(self.weights.values()))[0]

    def update(self, effective):
        if effective:
            remaining = sum(v for k, v in self.weights.items() if k != "Calm")
            transfer = min(.1, remaining)
            # Equal reduction among nonzero states, redistributing any shortfall.
            while transfer > 1e-12:
                active = [k for k, v in self.weights.items() if k != "Calm" and v > 1e-12]
                if not active:
                    break
                share = transfer / len(active)
                removed = 0.0
                for key in active:
                    delta = min(share, self.weights[key])
                    self.weights[key] -= delta
                    removed += delta
                self.weights["Calm"] += removed
                transfer -= removed
        return self.weights.copy()

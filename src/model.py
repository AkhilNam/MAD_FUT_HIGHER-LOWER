import pandas as pd
import os

class StatModel:
    def __init__(self, data_path):
        if not os.path.exists(data_path):
            raise FileNotFoundError(f"Data not found at {data_path}")
        self.df = pd.read_csv(data_path)
        # Normalize columns just in case
        self.df.columns = [c.strip() for c in self.df.columns]

    def get_probability(self, current_value, stat_type, position):
        """
        Returns probability tuple: (P(Higher), P(Lower), Advice)
        """
        stat_map = {
            'PAC': 'PACE',
            'SHO': 'SHOOTING',
            'PAS': 'PASSING',
            'DRI': 'DRIBBLING',
            'DEF': 'DEFENDING',
            'PHY': 'PHYSICAL',
            'RATING': 'RATING'
        }
        
        col = stat_map.get(stat_type, stat_type)
        
        if col not in self.df.columns:
            # Try to be flexible if headers vary
            return 0.5, 0.5, f"UNKNOWN_STAT_{col}"

        # Filter by position
        # If position is None, take global distribution? Or return unsure.
        subset = self.df
        if position:
            # Check for POSITION column (case-insensitive try)
            pos_col = 'POSITION' if 'POSITION' in self.df.columns else 'Position'
            
            subset = self.df[self.df[pos_col] == position]
            if len(subset) < 3:
                # Fallback to similar positions (e.g. LWB -> LB) or global
                subset = self.df 

        if len(subset) == 0:
            return 0.5, 0.5, "NO_DATA"

        values = subset[col].astype(float).values
        
        # Calculate P(Lower) = P(X < current) + 0.5 * P(X == current) -> Strictly lower?
        # Game rules: Usually tie is a loss or push. Assuming tie is LOSS for "HIGHER" and "LOWER"?
        # Usually it asks "Higher or Lower". if equal -> usually correct if you pick either? Or loss?
        # Safe bet: P(Lower) = Mean(x < current)
        
        # Let's count strictly higher and strictly lower
        n_higher = (values > current_value).sum()
        n_lower = (values < current_value).sum()
        n_equal = (values == current_value).sum()
        total = len(values)

        p_higher = n_higher / total
        p_lower = n_lower / total
        
        # If equal counts, it's safer to just compare pure probs.
        
        if p_higher > p_lower:
            advice = "HIGHER"
            prob = p_higher
        elif p_lower > p_higher:
            advice = "LOWER"
            prob = p_lower
        else:
            advice = "EITHER"
            prob = 0.5

        return p_higher, p_lower, advice


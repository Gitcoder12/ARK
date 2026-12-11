# Repeated-Game Cooperation Experiments

ARK includes a deterministic repeated Prisoner's Dilemma simulator for testing
cooperation strategies under explicit payoff assumptions.

## Included strategies

- **Always Cooperate** — cooperates every round.
- **Always Defect** — defects every round.
- **Tit for Tat** — cooperates first, then mirrors the opponent's last action.

## Payoffs

The simulator uses the conventional ordering:

`temptation > reward > punishment > sucker`

The defaults are `(T, R, P, S) = (5, 3, 1, 0)`. Each match reports per-round
outcomes, cumulative scores, and the mutual-cooperation rate.

## Interpretation limits

A strategy's result is conditional on the payoff matrix, opponent population,
memory, horizon, and interaction rules. A finite tournament does not establish
that cooperation universally dominates defection, nor does it define human
values. Use this simulator to compare hypotheses and expose assumptions.

## Example

```python
from ark.evaluation.cooperation import TitForTat, play_match

result = play_match(TitForTat(), TitForTat(), rounds=20)
print(result.total_a, result.mutual_cooperation_rate)
```

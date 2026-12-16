# Spec: a name line showing "(M)" or "(F)" teaches no second f

## Cause

Sample 39's row says "Blue Calaf", but its description shows "Blue Calaf (F)": the game adds "(M)" or "(F)" after equipment
only one gender can wear (docs/game-data.md; Blue Calaf, 1051023, is female). The learner took the line as "Blue Calaf" and put
"(F)" into the last word's f, so f had two inks. No sample was wrong; none is dropped.

## Changes

- `descriptions.shown_forms(name)`: how a name line shows an item, with "(M)" or "(F)" from `items.gender` of its IDs, both
  forms when the name's items differ, the plain name otherwise. A Cash Shop item whose own name ends in "(M)" or "(F)" keeps
  just its name.
- `description_font._settle` tries each candidate in those forms, so the tool learns "(" and ")".

## Acceptance criteria

1. A line showing "Name (F)" whose row says "Name" is taken as "Name (F)" and teaches "(" and ")", never a second f.
2. `shown_forms` gives the mark from the item's ID, both forms for mixed names, the plain name otherwise, an own-name Cash
   Shop item unchanged.
3. The real run writes the windows overlay with no letter lost.
4. The taken lines are committed as two-colour crops; a run from them alone learns the same letters.
5. Every committed crop reads as its name or not at all, never as another.
6. Before and after numbers are measured and recorded.

## Non-goals

Touching letters other than "tt"; sample 42 (a long line no candidate fits yet); orange (+N) names.

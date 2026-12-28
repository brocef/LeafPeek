//! What it costs, on average, to make a scrolled piece of equipment: buy a clean one and scroll it until it has at least the wanted stats, starting again with a
//! clean one whenever that can no longer happen. Nothing here knows the store or a picture. Follows `scrolling.py`.
//!
//! The state is how many slots are left and what is still needed of each wanted stat. A state's value is the mesos still to spend, counting the clean items
//! bought after it, until an item is finished. At each state the choice is to start again (buy another clean item, costing C, the whole cost from the start) or to
//! use one of the scrolls: its price, then with chance p the state after success (one slot fewer, the need lowered by what it adds); otherwise the item survives
//! with chance 1 - d and is in the state with one slot fewer and the same need, or is destroyed and costs C again. With no slots left and something needed, the
//! value is C. C itself is the clean price plus the start's value. It is found in rounds, from a guess above the answer: under the choices that are best at a guess,
//! each state's value is a + (1 - q) * C, with a the mesos spent before it finishes or starts again, and q the chance that it finishes without starting again,
//! worked out directly and never as 1 minus a chance (so a q of 1e-13 keeps its digits). The next guess is (clean + a) / q at the start.

use std::collections::BTreeSet;

use crate::db::{Answer, Trouble};

/// States times scrolls, in a round, above which nothing is worked out.
const LIMIT: usize = 2_000_000;
/// The rounds always stop within a few.
const MOST_ROUNDS: usize = 100;
/// The guesses stop when C changes by less than this part of itself.
const CLOSE: f64 = 1e-9;

/// A scroll to use.
#[derive(Debug, Clone, PartialEq)]
pub struct Choice {
    pub name: String,
    pub price: f64,
    /// 0 to 1.
    pub success: f64,
    /// The chance that a failure destroys the item, 0 to 1.
    pub destroy: f64,
    /// What it adds to each wanted stat when it works, in the target's order.
    pub adds: Vec<i64>,
}

impl Choice {
    fn helps(&self, target: &[i64]) -> bool {
        self.adds.iter().zip(target).any(|(add, wanted)| *add > 0 && *wanted > 0)
    }
}

#[derive(Debug, Clone)]
pub struct Cost {
    /// The clean item's price included.
    pub expected: f64,
    /// The scroll to use first; None when nothing is needed.
    pub first: Option<String>,
    /// Each round's guess of C, for the tests. Two costs are equal whatever these are.
    pub guesses: Vec<f64>,
}

impl PartialEq for Cost {
    fn eq(&self, other: &Self) -> bool {
        (self.expected, &self.first) == (other.expected, &other.first)
    }
}

#[derive(Debug, Clone, PartialEq)]
pub enum Made {
    Cost(Cost),
    /// The target cannot be made in the slots, even with every scroll working.
    Unreachable,
    /// Too many stats, slots or scrolls to work out (`LIMIT`).
    TooMany,
}

/// Whether some sequence of at most `slots` of the choices, every one working, gives at least `target`; prices play no part. The verdict asks it with scrolls
/// whose price has not been seen, to tell "a price is missing" from "can't be made".
pub fn reachable(choices: &[Choice], target: &[i64], slots: i64) -> bool {
    let target: Vec<i64> = target.iter().map(|wanted| (*wanted).max(0)).collect();
    let none = vec![0; target.len()];
    let useful: Vec<&Choice> = choices.iter().filter(|choice| choice.success > 0.0 && choice.helps(&target)).collect();
    let mut needs = BTreeSet::from([target]);
    for _ in 0..slots {
        if needs.contains(&none) {
            break;
        }
        let further: Vec<Vec<i64>> = needs.iter().flat_map(|need| useful.iter().map(|choice| lowered(need, choice))).collect();
        needs.extend(further);
    }
    needs.contains(&none)
}

fn lowered(need: &[i64], choice: &Choice) -> Vec<i64> {
    need.iter().zip(&choice.adds).map(|(need, add)| (need - add).max(0)).collect()
}

/// A scroll as the rounds take it.
struct Step {
    price: f64,
    success: f64,
    /// The chance that the item survives a failure.
    keep: f64,
    /// Where its success leads from each need.
    after: Vec<usize>,
}

/// What all rounds have in common. A need has a number; 0 is the one of which nothing is left.
struct Plan {
    clean: f64,
    steps: Vec<Step>,
    slots: i64,
    /// The number of the whole need.
    start: usize,
    needs: usize,
}

/// For one need: the mesos spent, and the chance that it is finished.
#[derive(Debug, Clone, Copy)]
struct Way {
    spent: f64,
    chance: f64,
}

const FINISHED: Way = Way { spent: 0.0, chance: 1.0 };
const NOTHING: Way = Way { spent: 0.0, chance: 0.0 };

/// What is done at each need, for each number of slots left from 1 up: the number of a scroll, or None to start again.
type Policy = Vec<Vec<Option<usize>>>;

/// The first of the smallest, as numpy's `argmin`.
fn least(values: impl Iterator<Item = f64>) -> Option<(usize, f64)> {
    values.enumerate().reduce(|best, one| if one.1 < best.1 { one } else { best })
}

/// The expected mesos to make an item with at least `target` of each stat in `slots` slots, from a clean one at `clean`.
pub fn cost(clean: f64, choices: &[Choice], target: &[i64], slots: i64) -> Answer<Made> {
    let target: Vec<i64> = target.iter().map(|wanted| (*wanted).max(0)).collect();
    if target.iter().all(|wanted| *wanted == 0) {
        return Ok(Made::Cost(Cost { expected: clean, first: None, guesses: Vec::new() }));
    }
    let choices: Vec<&Choice> = choices.iter().filter(|choice| choice.helps(&target)).collect();
    if choices.is_empty() {
        return Ok(Made::Unreachable);
    }
    let size = |wanted: i64| usize::try_from(wanted).unwrap_or(0).saturating_add(1);
    let needs = target.iter().fold(1_usize, |many, wanted| many.saturating_mul(size(*wanted)));
    if size(slots).saturating_mul(needs).saturating_mul(choices.len()) > LIMIT {
        return Ok(Made::TooMany);
    }
    // The needs in Python's order: the last stat changes first
    let number = |need: &[i64]| need.iter().zip(&target).fold(0, |found, (need, wanted)| found * size(*wanted) + size(*need) - 1);
    let mut every: Vec<Vec<i64>> = vec![Vec::new()];
    for wanted in &target {
        every = every.iter().flat_map(|need| (0..=*wanted).map(move |one| [need.as_slice(), &[one]].concat())).collect();
    }
    let step = |choice: &&Choice| {
        let after = every.iter().map(|need| number(&lowered(need, choice))).collect();
        Step { price: choice.price, success: choice.success, keep: 1.0 - choice.destroy, after }
    };
    let plan = Plan { clean, steps: choices.iter().map(step).collect(), slots, start: number(&target), needs };
    let Some(mut guess) = plan.first_guess() else { return Ok(Made::Unreachable) };
    let (mut guesses, mut before) = (Vec::new(), None);
    for _ in 0..MOST_ROUNDS {
        guesses.push(guess);
        let (way, policy) = plan.round(guess);
        if way.chance == 0.0 {
            return Err(Trouble::Broken("the choices above the answer never finish; this is a defect, not a figure"));
        }
        let next = (clean + way.spent) / way.chance;
        if before.as_ref() == Some(&policy) || (next - guess).abs() < CLOSE * guess {
            let first = policy.last().and_then(|layer| *layer.get(plan.start)?).and_then(|number| choices.get(number));
            return Ok(Made::Cost(Cost { expected: next, first: first.or(choices.last()).map(|choice| choice.name.clone()), guesses }));
        }
        (guess, before) = (next, Some(policy));
    }
    Err(Trouble::Broken("the cost to make an item did not settle"))
}

fn at<T: Copy>(them: &[T], place: usize, otherwise: T) -> T {
    them.get(place).copied().unwrap_or(otherwise)
}

impl Plan {
    /// None when no sequence of at most `slots` scrolls, every one working, reaches the target. Otherwise a guess of the cost at least as high as the answer: the
    /// clean price and the prices of such a sequence, over the product of their chances. That is the cost of "buy a clean one, use that sequence, start again at
    /// any failure", which can be carried out. The sequence is chosen state by state by that figure; any that reaches the target gives a guess above the answer,
    /// and a lower one only saves rounds. Follows `_reachable`.
    fn first_guess(&self) -> Option<f64> {
        const NEVER: Way = Way { spent: f64::INFINITY, chance: 0.0 };
        let figure = |way: Way| if way.chance > 0.0 { (self.clean + way.spent) / way.chance } else { f64::INFINITY };
        let mut ways: Vec<Way> = (0..self.needs).map(|need| if need == 0 { FINISHED } else { NEVER }).collect();
        for _ in 0..self.slots {
            let next = |need: usize| {
                if need == 0 {
                    return FINISHED;
                }
                let with = |step: &Step| {
                    let after = at(&ways, at(&step.after, need, 0), NEVER);
                    Way { spent: step.price + after.spent, chance: after.chance * step.success }
                };
                let best = least(self.steps.iter().map(|step| figure(with(step)))).filter(|(_, figure)| figure.is_finite());
                best.and_then(|(number, _)| self.steps.get(number)).map_or(NEVER, with)
            };
            ways = (0..self.needs).map(next).collect();
        }
        let way = at(&ways, self.start, NEVER);
        way.spent.is_finite().then_some((self.clean + way.spent) / way.chance)
    }

    /// For a guess of C: the start's a and q under the choices that are best at that guess, and these choices. Follows `_evaluate`.
    fn round(&self, guess: f64) -> (Way, Policy) {
        // With no slots left nothing more is spent, and only a finished item finishes
        let mut ways: Vec<Way> = (0..self.needs).map(|need| if need == 0 { FINISHED } else { NOTHING }).collect();
        let mut policy = Vec::new();
        for left in 1..=self.slots {
            let value: Vec<f64> = ways.iter().map(|way| way.spent + (1.0 - way.chance) * guess).collect();
            let next = |need: usize| {
                if need == 0 {
                    return (FINISHED, None);
                }
                let scrolled = |step: &Step| {
                    let (after, here) = (at(&value, at(&step.after, need, 0), 0.0), at(&value, need, 0.0));
                    step.price + step.success * after + (1.0 - step.success) * (step.keep * here + (1.0 - step.keep) * guess)
                };
                let Some((number, best)) = least(self.steps.iter().map(scrolled)) else { return (NOTHING, None) };
                // Starting again costs C and finishes nothing; at the start it would only begin the same state again
                let again = best > guess && !(left == self.slots && need == self.start);
                let Some(step) = self.steps.get(number).filter(|_| !again) else { return (NOTHING, None) };
                let (after, here) = (at(&ways, at(&step.after, need, 0), NOTHING), at(&ways, need, NOTHING));
                let spent = step.price + step.success * after.spent + (1.0 - step.success) * step.keep * here.spent;
                let chance = step.success * after.chance + (1.0 - step.success) * step.keep * here.chance;
                (Way { spent, chance }, Some(number))
            };
            let (found, layer) = (0..self.needs).map(next).unzip();
            ways = found;
            policy.push(layer);
        }
        (at(&ways, self.start, NOTHING), policy)
    }
}

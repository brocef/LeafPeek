//! Means, middles and sorting with the very answers of NumPy. A sum of numbers with fractions depends on the order of adding, so that is copied.

use std::cmp::Ordering;

/// The sum in NumPy's order: up to 128 numbers in eight running sums, more in two halves, each summed in the same way.
fn sum(values: &[f64]) -> f64 {
    if values.len() < 8 {
        return values.iter().fold(-0.0, |sum, value| sum + value);
    }
    if values.len() > 128 {
        let half = values.len() / 2;
        let (first, second) = values.split_at(half - half % 8);
        return sum(first) + sum(second);
    }
    let (eights, rest) = values.as_chunks::<8>();
    let mut sums = [-0.0; 8];
    for eight in eights {
        for (sum, value) in sums.iter_mut().zip(eight) {
            *sum += value;
        }
    }
    let [a, b, c, d, e, f, g, h] = sums;
    rest.iter().fold(((a + b) + (c + d)) + ((e + f) + (g + h)), |sum, value| sum + value)
}

/// `np.mean` of numbers that lie next to each other in memory, as those that a mask picked do, or those of one pixel. None for no numbers, where
/// NumPy warns and gives "not a number". True and false: count, and divide.
pub fn mean(values: &[f64]) -> Option<f64> {
    (!values.is_empty()).then(|| sum(values) / values.len() as f64)
}

fn sorted(values: &[f64]) -> Vec<f64> {
    let mut sorted = values.to_vec();
    sorted.sort_unstable_by(f64::total_cmp);
    sorted
}

/// `np.median`: the middle one, or the mean of the two in the middle. None for no numbers.
pub fn median(values: &[f64]) -> Option<f64> {
    let sorted = sorted(values);
    let half = sorted.len() / 2;
    let upper = sorted.get(half)?;
    if sorted.len() % 2 == 1 { Some(*upper) } else { Some((sorted.get(half - 1)? + upper) / 2.0) }
}

/// `np.percentile(values, percent)`: the number that so many percent of them lie below, blended between two neighbours. None for no numbers.
pub fn percentile(values: &[f64], percent: f64) -> Option<f64> {
    let sorted = sorted(values);
    let place = (sorted.len().checked_sub(1)?) as f64 * (percent / 100.0);
    let below = *sorted.get(place.floor() as usize)?;
    let above = sorted.get(place.floor() as usize + 1).copied().unwrap_or(below);
    let (share, apart) = (place - place.floor(), above - below);
    // NumPy starts from the nearer one, so that a share of 1 gives exactly the upper one.
    Some(if share >= 0.5 { above - apart * (1.0 - share) } else { below + apart * share })
}

/// The places of the values from the smallest to the largest, equal ones in the order they stand in: `np.argsort(values, kind="stable")`.
pub fn order<T: PartialOrd>(values: &[T]) -> Vec<usize> {
    let mut places: Vec<(usize, &T)> = values.iter().enumerate().collect();
    places.sort_by(|(_, one), (_, other)| one.partial_cmp(other).unwrap_or(Ordering::Equal));
    places.into_iter().map(|(place, _)| place).collect()
}

/// The place of the largest value, and of equal ones the first: `np.argmax`. None for no values.
pub fn first_largest<T: PartialOrd + Copy>(values: &[T]) -> Option<usize> {
    let mut best: Option<(usize, T)> = None;
    for (place, &value) in values.iter().enumerate() {
        if best.is_none_or(|(_, largest)| value > largest) {
            best = Some((place, value));
        }
    }
    best.map(|(place, _)| place)
}

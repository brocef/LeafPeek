//! Sums and limits of numbers with a fraction, to the last bit as Python has them.

/// The sum of these numbers as Python's `sum` gives it since 3.12: it carries along what each addition of fractions loses.
pub fn sum(numbers: impl Iterator<Item = f64>) -> f64 {
    let (mut total, mut lost) = (0.0_f64, 0.0_f64);
    for number in numbers {
        let next = total + number;
        lost += if total.abs() >= number.abs() { (total - next) + number } else { (number - next) + total };
        total = next;
    }
    if lost != 0.0 && lost.is_finite() { total + lost } else { total }
}

/// The smaller number; the first when they are equal.
pub fn least(first: f64, others: impl IntoIterator<Item = f64>) -> f64 {
    others.into_iter().fold(first, |least, one| if one < least { one } else { least })
}

/// The larger number; the first when they are equal.
pub fn most(first: f64, others: impl IntoIterator<Item = f64>) -> f64 {
    others.into_iter().fold(first, |most, one| if one > most { one } else { most })
}

/// The middle one, or the mean of the two in the middle; None of no numbers. Follows Python's `statistics.median`.
pub fn median(numbers: impl IntoIterator<Item = f64>) -> Option<f64> {
    let mut sorted: Vec<f64> = numbers.into_iter().collect();
    sorted.sort_by(f64::total_cmp);
    let half = sorted.len() / 2;
    let upper = *sorted.get(half)?;
    if sorted.len() % 2 == 1 { Some(upper) } else { Some((sorted.get(half - 1)? + upper) / 2.0) }
}

/// The sum as Python's `sum` gives it: since 3.12 it keeps what each step rounds away and adds it at the end (Neumaier's way).
pub fn sum(numbers: impl IntoIterator<Item = f64>) -> f64 {
    let (mut total, mut lost) = (0.0_f64, 0.0_f64);
    for number in numbers {
        let next = total + number;
        lost += if total.abs() >= number.abs() { (total - next) + number } else { (number - next) + total };
        total = next;
    }
    if lost != 0.0 && lost.is_finite() { total + lost } else { total }
}

#[cfg(test)]
mod tests {
    use super::sum;

    #[test]
    fn a_sum_keeps_what_each_step_rounds_away() {
        assert_eq!(sum([0.1; 10]), 1.0);
        assert_eq!(sum([1e100, 1.0, -1e100]), 1.0);
        assert_eq!(sum([]), 0.0);
    }
}

//! Python's `random.Random`: the same numbers from the same seed. For the developers' tools alone, whose made-up and chosen things must be those that Python's
//! tools made up and chose. No secret may come from it.

use std::collections::HashSet;

const SIZE: usize = 624;
const MIDDLE: usize = 397;

/// The numbers that follow from a seed (the Mersenne Twister, MT19937).
pub struct Random {
    state: [u32; SIZE],
    next: usize,
}

impl Random {
    /// `random.Random(seed)`, for a seed that is a whole number below 2^32.
    pub fn new(seed: u32) -> Self {
        let mut state = [0; SIZE];
        let mut before = 19_650_218_u32;
        for (at, value) in (0_u32..).zip(&mut state) {
            if at > 0 {
                before = 1_812_433_253_u32.wrapping_mul(before ^ (before >> 30)).wrapping_add(at);
            }
            *value = before;
        }
        let mut one = Self { state, next: SIZE };
        // The seed is mixed in as a key of one number, as `init_by_array` of Python's `_randommodule.c` does it
        let mut at = 1;
        for _ in 0..SIZE {
            one.mix(at, 1_664_525, seed);
            at = one.after(at);
        }
        for _ in 1..SIZE {
            one.mix(at, 1_566_083_941, (at as u32).wrapping_neg());
            at = one.after(at);
        }
        one.put(0, 0x8000_0000);
        one
    }

    fn at(&self, at: usize) -> u32 {
        self.state.get(at % SIZE).copied().unwrap_or_default()
    }

    fn put(&mut self, at: usize, value: u32) {
        if let Some(place) = self.state.get_mut(at) {
            *place = value;
        }
    }

    fn mix(&mut self, at: usize, times: u32, plus: u32) {
        let before = self.at(at + SIZE - 1);
        self.put(at, (self.at(at) ^ (before ^ (before >> 30)).wrapping_mul(times)).wrapping_add(plus));
    }

    /// The place after this one. Behind the last comes the second, and the first gets the last one's value.
    fn after(&mut self, at: usize) -> usize {
        if at + 1 < SIZE {
            return at + 1;
        }
        self.put(0, self.at(SIZE - 1));
        1
    }

    fn word(&mut self) -> u32 {
        if self.next >= SIZE {
            for at in 0..SIZE {
                let both = (self.at(at) & 0x8000_0000) | (self.at(at + 1) & 0x7fff_ffff);
                self.put(at, self.at(at + MIDDLE) ^ (both >> 1) ^ if both & 1 == 1 { 0x9908_b0df } else { 0 });
            }
            self.next = 0;
        }
        let mut word = self.at(self.next);
        self.next += 1;
        word ^= word >> 11;
        word ^= (word << 7) & 0x9d2c_5680;
        word ^= (word << 15) & 0xefc6_0000;
        word ^ (word >> 18)
    }

    /// `random()`: at least 0 and below 1.
    pub fn fraction(&mut self) -> f64 {
        let (high, low) = (self.word() >> 5, self.word() >> 6);
        (f64::from(high) * 67_108_864.0 + f64::from(low)) / 9_007_199_254_740_992.0
    }

    /// `uniform(low, high)`.
    pub fn uniform(&mut self, low: f64, high: f64) -> f64 {
        low + (high - low) * self.fraction()
    }

    /// `_randbelow(end)`: a whole number from 0 on and below `end`; 0 when `end` is 0.
    pub fn below(&mut self, end: u32) -> u32 {
        let Some(shift) = end.checked_ilog2().map(|digits| 31 - digits) else { return 0 };
        loop {
            let found = self.word() >> shift;
            if found < end {
                return found;
            }
        }
    }

    /// `randint(low, high)`, both ends included.
    pub fn whole(&mut self, low: i64, high: i64) -> i64 {
        low + i64::from(self.below(u32::try_from(high - low + 1).unwrap_or_default()))
    }

    /// `sample(all, count)`: so many of these, none twice, in the order in which they were chosen. Never more than there are.
    pub fn sample<T: Clone>(&mut self, all: &[T], count: usize) -> Vec<T> {
        let count = count.min(all.len());
        // Python takes another way where few of many are chosen, which asks for other numbers
        let mut small = 21;
        if count > 5 {
            let mut set = 1;
            while set < count * 3 {
                set *= 4;
            }
            small += set;
        }
        let mut chosen = Vec::with_capacity(count);
        if all.len() <= small {
            let mut left = all.to_vec();
            for _ in 0..count {
                chosen.push(left.swap_remove(self.below(left.len() as u32) as usize));
            }
            return chosen;
        }
        let mut taken = HashSet::new();
        while chosen.len() < count {
            let at = self.below(all.len() as u32) as usize;
            if taken.insert(at) {
                chosen.extend(all.get(at).cloned());
            }
        }
        chosen
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// What Python 3.14 gives for the same calls.
    #[test]
    fn the_numbers_are_python_s() {
        let mut random = Random::new(0);
        let all: Vec<u32> = (0..1000).collect();
        assert_eq!(random.sample(&all, 5), [864, 394, 776, 911, 430]);
        assert_eq!((random.fraction(), random.uniform(0.88, 1.14), random.whole(1, 90)), (0.040_484_378_180_777_55, 1.131_020_870_454_098_5, 63));
    }

    #[test]
    fn both_ways_of_choosing_are_python_s() {
        let mut random = Random::new(7);
        let mut digest = |all: u32, count: usize| {
            let chosen = random.sample(&(0..all).collect::<Vec<_>>(), count);
            assert_eq!(chosen.len(), count);
            (1_u64..).zip(chosen).map(|(place, one)| place * u64::from(one)).sum::<u64>() % 1_000_003
        };
        let cases =
            [(300, 300, 809_032), (1000, 300, 444_287), (1045, 300, 957_298), (1046, 300, 259_560), (5000, 300, 462_918), (9, 6, 64), (21, 5, 169), (22, 5, 217), (86, 6, 687)];
        for (all, count, wanted) in cases {
            assert_eq!(digest(all, count), wanted, "{count} of {all}");
        }
        assert_eq!((digest(1, 1), digest(4, 0)), (0, 0));
        assert_eq!((random.fraction(), Random::new(u32::MAX).fraction()), (0.955_696_543_489_570_3, 0.635_357_444_134_117_3));
    }
}

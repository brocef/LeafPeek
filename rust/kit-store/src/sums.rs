//! XXH64 by Yann Collet, with 0 as its start: a published checksum of 64 bits (https://github.com/Cyan4973/xxHash, doc/xxhash_spec.md). It tells contents apart that differ by chance. It is no protection against contents that are made to have
//! the same one.

const A: u64 = 0x9E37_79B1_85EB_CA87;
const B: u64 = 0xC2B2_AE3D_27D4_EB4F;
const C: u64 = 0x1656_67B1_9E37_79F9;
const D: u64 = 0x85EB_CA77_C2B2_AE63;
const E: u64 = 0x27D4_EB2F_1656_67C5;

fn round(lane: u64, word: u64) -> u64 {
    lane.wrapping_add(word.wrapping_mul(B)).rotate_left(31).wrapping_mul(A)
}

pub fn sum(bytes: &[u8]) -> u64 {
    let (blocks, rest) = bytes.as_chunks::<32>();
    let mut sum = if blocks.is_empty() { E } else { of_blocks(blocks) };
    sum = sum.wrapping_add(bytes.len() as u64);
    let (words, rest) = rest.as_chunks::<8>();
    for word in words {
        sum = (sum ^ round(0, u64::from_le_bytes(*word))).rotate_left(27).wrapping_mul(A).wrapping_add(D);
    }
    let (halves, rest) = rest.as_chunks::<4>();
    for half in halves {
        sum = (sum ^ u64::from(u32::from_le_bytes(*half)).wrapping_mul(A)).rotate_left(23).wrapping_mul(B).wrapping_add(C);
    }
    for byte in rest {
        sum = (sum ^ u64::from(*byte).wrapping_mul(E)).rotate_left(11).wrapping_mul(A);
    }
    sum = (sum ^ (sum >> 33)).wrapping_mul(B);
    sum = (sum ^ (sum >> 29)).wrapping_mul(C);
    sum ^ (sum >> 32)
}

fn of_blocks(blocks: &[[u8; 32]]) -> u64 {
    let mut lanes = [A.wrapping_add(B), B, 0, 0_u64.wrapping_sub(A)];
    for block in blocks {
        for (lane, word) in lanes.iter_mut().zip(block.as_chunks::<8>().0) {
            *lane = round(*lane, u64::from_le_bytes(*word));
        }
    }
    let all = lanes.iter().zip([1, 7, 12, 18]).fold(0_u64, |all, (lane, by)| all.wrapping_add(lane.rotate_left(by)));
    lanes.iter().fold(all, |sum, lane| (sum ^ round(0, *lane)).wrapping_mul(A).wrapping_add(D))
}

#[cfg(test)]
mod tests {
    use super::sum;

    /// So many bytes in which no two blocks are alike.
    fn bytes(size: u32) -> Vec<u8> {
        (0..size).map(|n| (n.wrapping_mul(2_654_435_761) >> 24) as u8).collect()
    }

    #[test]
    fn it_gives_the_published_values() {
        for (text, wanted) in [
            ("", 0xEF46_DB37_51D8_E999),
            ("a", 0xD24E_C4F1_A98C_6E5B),
            ("abc", 0x44BC_2CF5_AD77_0999),
            ("xxhash", 0x32DD_3895_2C4B_C720),
            ("Nobody inspects the spammish repetition", 0xFBCE_A83C_8A37_8BF1),
        ] {
            assert_eq!(sum(text.as_bytes()), wanted, "{text:?}");
        }
    }

    /// Node's zstd writes the lower half of this checksum behind what it packs: `zlib.zstdCompressSync(bytes, { params: { [zlib.constants.ZSTD_c_checksumFlag]: 1 } }).readUInt32LE(length - 4)`, asked of Node 24.17 on 1 January 2027.
    #[test]
    fn it_gives_what_node_has_for_whole_parts() {
        for (size, wanted) in ZSTD {
            assert_eq!(sum(&bytes(size)) as u32, wanted, "{size} bytes");
        }
    }

    const ZSTD: [(u32, u32); 4] = [(4096, 0x991B_F106), (4095, 0x6646_52E8), (512, 0x3F00_0978), (45, 0xF5F6_37BF)];
}

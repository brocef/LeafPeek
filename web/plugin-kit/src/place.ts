/** The place of an entry of a list, in words: the second of "panel 1, rows" is "panel 1, row 2". */
export const entryOf = (list: string, at: number): string => `${list.replace(/(row|cell|piece|part|pair|choice|reference|range|point)s$/, "$1")} ${at + 1}`;

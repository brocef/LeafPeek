# Spec: the trial for the Market Analyzer

**Written after the work,** on 31 December 2026, so that the record is whole. What was to be tried, and the limits, stood in the request and in section 12 of the parent's spec before the trial began. Nothing was changed in them afterwards.

## Capability changes

None. The trial's code is never merged, so no player and no author of a plugin gets anything from it.

## Problem

The Market Analyzer is to be written in TypeScript and to run shut in, with its records in SQLite. Nobody knew whether it is fast enough there with a year of records, or how large SQLite is as a program of its own.

## Goals

1. Numbers for each limit in the request, with the computer and the date.
2. The same for the Rust version, where it can be compared.
3. What the kit's database has to be like.

## Non-goals

- The Market Analyzer itself. Only its labels, its heaviest questions and one save are written.
- Code that can be merged.

## Design

A plugin `trial_market` in TypeScript runs behind the guard, with SQLite from the package `rusqlite` as a small program of its own. Its store of 121.9 MB is made up from a seed. The labels and answers are compared with those of the Rust version, so that a quick wrong answer does not count.

## Acceptance criteria

1. Each limit of the request has a number, as a comment on this item and on the Market Analyzer's (the parent's criterion 24).
2. The TypeScript version gives the same labels and answers as the Rust version for the made-up shops and questions.
3. For each limit that fails there is a proposal.
4. No package from outside was added, and nothing of the trial is in `main`.

## Risks

- **A fast Mac.** The numbers say little about a slow computer, Windows, Firefox or Safari.
- **Made-up records** can be easier or harder than real ones.

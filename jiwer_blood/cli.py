# jiwer-blood: a rebuild of JiWER 4.0.0 (Copyright 2018 - present 8x8, Inc.) in the Blood language.
# Licensed under the Apache License, Version 2.0; see LICENSE.
"""The command line: error rates of two text files."""
import pathlib

import click
from click import command

from . import alignment, process, transformations
from ._names import runnable, settle


def _sentences(path):
    with path.open("r") as f:
        return [line for line in map(str.strip, f) if len(line) > 1]


@command()
@click.option("-r", "--reference", "reference_file", type=pathlib.Path, required=True,
              help="Path to new-line delimited text file of reference sentences.")
@click.option("-h", "--hypothesis", "hypothesis_file", type=pathlib.Path, required=True,
              help="Path to new-line delimited text file of hypothesis sentences.")
@click.option("--cer", "-c", "compute_cer", is_flag=True, default=False, help="Compute CER instead of WER.")
@click.option("--align", "-a", "show_alignment", is_flag=True, default=False,
              help="Print alignment of each sentence.")
@click.option("--global", "-g", "global_alignment", is_flag=True, default=False,
              help="Apply a global minimal alignment between reference and hypothesis sentences "
                   "before computing the WER.")
def cli(reference_file: pathlib.Path, hypothesis_file: pathlib.Path, compute_cer: bool, show_alignment: bool,
        global_alignment: bool):
    """
    JiWER is a python tool for computing the word-error-rate of ASR systems. To use
    this CLI, store the reference and hypothesis sentences in a text file, where
    each sentence is delimited by a new-line character.
    The text files are expected to have an equal number of lines, unless the `-g` flag
    is used. The `-g` flag joins computation of the WER by doing a global minimal
    alignment.

    """
    refs, hyps = _sentences(reference_file), _sentences(hypothesis_file)
    if not global_alignment and len(refs) != len(hyps):
        raise ValueError(
            f"Number of reference sentences ({len(refs)} in '{reference_file}') and hypothesis sentences "
            f"({len(hyps)} in '{hypothesis_file}') do not match! Use the `--global` flag to compute the measures "
            "over a global alignment of the reference and hypothesis sentences."
        )
    run = process.process_characters if compute_cer else process.process_words
    if global_alignment:
        joined = transformations.cer_contiguous if compute_cer else transformations.wer_contiguous
        out = run(refs, hyps, reference_transform=joined, hypothesis_transform=joined)
    else:
        out = run(refs, hyps)
    if show_alignment:
        print(alignment.visualize_alignment(out, show_measures=True), end="")
    else:
        print(out.cer if compute_cer else out.wer)


settle(globals())
runnable(globals())

if __name__ == "__main__":
    cli()

<div align = "center">

# Levels

</div>

<div align = "justify">

Read this file when `--level` is given as `MODERATE` or `STARTER`, or when the request names a reader. `EXPERT` is in
`SKILL.md`. The user's words ("for beginners") count as the level, and the flag wins over them.

A level decides which terms are explained, in what form, and in what order. It never changes a claim, a limit, a
condition, a warning, or a command. Every level is written from the same source statements.

<div align = "center">

| What | `EXPERT` | `MODERATE` | `STARTER` |
| :---: | --- | --- | --- |
| Reader | Works in the field | Knew it once, or works next to it | New to it |
| Everyday term of the field | Bare | Bare | Explained |
| Specialist term | Nothing added | A clause where it first appears | Explained in the sentence that first needs it |
| Basics the source explains | Cut (a clause in the developer mode) | One sentence at most for each | Kept |
| Order | Limits and failures get the room | The point, then as the source has it | Climbs through the three levels |

</div>

## Moderate

A refresher: remind the reader, do not teach. Give a specialist term one clause where it first appears. Shorten a basic
that the source explains, and keep the source's own sentence when a clause would bend what it says. When the source has
no specialist term, say that the text reads the same as `EXPERT`.

## Starter

The text climbs from the first level to the last, so that a beginner who finishes it can read the `EXPERT` version:

  1. **Start from the very basics.** Open with the idea in plain words and one concrete picture of it. Explain only the
     everyday terms that the next part cannot do without.
  2. **Go on as `MODERATE`.** Tell how it works, and explain each specialist term in the sentence that first needs it,
     one new term at a time.
  3. **End as `EXPERT`.** Limits, exceptions, numbers, and failures, with every term used bare and the hardest material
     last. A term that occurs only here is explained at the end of part 2, or in a clause when it has no place there.

  * Never open with a row of definitions. When two stand side by side, move the second to where it is needed, and leave
    out one that nothing uses.
  * Every fact of the source, other than a definition, stands in part 2 or 3, so that a reader who skips part 1 loses
    none. The idea that opens part 1 may return in part 2, and nothing else is said twice. In a text of several pages
    the first line says where to start for a reader who knows the terms.
  * Under about 200 words the parts are only the order of the sentences. In a longer text each part gets a heading that
    names its content, such as "What Sound Is", never "Part 1".
  * The climb ends where the source ends. When it holds nothing for a specialist, say so in the report, and name what
    one would miss.
  * A developer document keeps the order of its sections, with setup first. The sections on constraints, failures, and
    reference are its part 3, and a term that several sections share gets one short list after the setup.

## Definitions

  * Use a plain word when the reader will not meet the term again. Define the ones they will, and for a unit say what
    one step of it means.
  * A definition could stand in the glossary of another text. It never says how much, how long, what counts as a pass,
    or why the author chose something, and it never stands where it reads as the cause of a claim. It has to be true of
    every use the text makes of the term.
  * The source's own definition comes first. A name that only this source uses is explained from the source, or left
    bare and named in the report.
  * All definitions together are no longer than the source. Beyond that, list the rest in one line as prerequisites.

## Example

**Source:** Our service keeps its data in SQLite with write-ahead logging (WAL) turned on. SQLite is a database that
lives in a single file. With WAL, readers do not block the writer and the writer does not block readers, but there can
still be only one writer at a time. All processes must run on the same host, because WAL does not work over a network
filesystem. A checkpoint runs when the WAL file reaches 1000 pages.

**`EXPERT`:** Our service keeps its data in SQLite with write-ahead logging (WAL) turned on. With WAL, readers do not
block the writer and the writer does not block readers, but there can still be only one writer at a time. All processes
must run on the same host, because WAL does not work over a network filesystem. A checkpoint runs when the WAL file
reaches 1000 pages.
*(Cut: what SQLite is.)*

**`MODERATE`:** Our service keeps its data in SQLite with write-ahead logging (WAL), which adds each change to a
separate file before it reaches the database. With WAL, readers do not block the writer and the writer does not block
readers, but there can still be only one writer at a time. All processes must run on the same host, because WAL does not
work over a network filesystem. A checkpoint, which copies the changes into the database, runs when the WAL file reaches
1000 pages. *(Added: a clause each for WAL and checkpoint. Cut: what SQLite is.)*

**`STARTER`:** Our service keeps its data in one file, and programs can read it while another one changes it. The file
belongs to SQLite, a database that lives in a single file. A program that looks data up is a reader, and one that
changes data is a writer.

The service runs SQLite with write-ahead logging (WAL): a change is first added to a separate file, the WAL file, and
copied into the database later. The copying is called a checkpoint. With WAL, readers do not block the writer and the
writer does not block readers, but there can still be only one writer at a time.

All processes must run on the same host, because WAL does not work over a network filesystem. A checkpoint runs when the
WAL file reaches 1000 pages, the blocks of fixed size in which SQLite stores data.
*(Added: reader, writer, WAL, checkpoint, page.)*

</div>

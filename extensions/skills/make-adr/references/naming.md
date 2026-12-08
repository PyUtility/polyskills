<div align = "center">

# Naming, Numbering, and the Index

</div>

<div align = "justify">

How a record is numbered and named, and how the `README.md` of the decisions directory lists it. Read it before the
first round, when the index shows the next number and any missing record, and again at the **Write** step (see
[SKILL.md](../SKILL.md)).

## Naming and Numbering

  * **Number**: five digits, zero-padded, one above the highest number in the directory; the first record is `00001`.
  * **No deletion**: a record is never deleted. A gap in the numbers, an index row without its file, or a deletion in
    `git log --diff-filter=D -- <directory>` means one was. Stop and ask the user what to do. The default is to
    renumber the records after the gap so that the numbers run without a hole, renaming each file with `git mv`, and to
    update every link to them: the index, the `ADR-XXXXX` references and links in other records, and every other file
    in the repository that names them. Say that commits and issues outside the repository keep the old numbers.
  * **Title**: a short imperative phrase in Title Case that names the choice, not the problem: "Use PostgreSQL for
    Session Storage", not "Session Storage Discussion". The same text goes in `File Title` and in the `#` heading. An
    addition never changes the title or the file name.
  * **Slug**: the title in lowercase kebab-case, ASCII only, without punctuation, starting with the verb:
    `00007-use-postgresql-for-session-storage.md`. Keep it under about 50 characters by dropping filler words.
  * **Reference**: name a record as `ADR-00007` in frontmatter values, and link to its file in the body.
  * **Collision**: when two branches add the same number, the record merged second takes the next free number, and its
    links and index row move with it.

## The Index

The `README.md` of the decisions directory lists every record. Keep its text from the template and any text the user
added; change only the two tables.

  * **Records table**: one row per record, in number order: the number (`00007`), the slug linked to its file
    (`[use-postgresql-for-session-storage](00007-use-postgresql-for-session-storage.md)`), the status flag, and
    the tags exactly as in the record. An addition that brings new tags updates them in the row.
  * **Replacement table**: one row per replacement, the old file and the new one, both linked. A chain keeps every row
    (`00002` to `00005`, then `00005` to `00009`), and no row is ever removed. It stays empty until a record is
    replaced.
  * Every record has exactly one row, every row points to a file that exists, and every flag matches the status in
    the record. **Repair** rebuilds both tables from the records and reports each row it changed.

</div>

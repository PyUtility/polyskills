<div align = "center">

# Work Order

</div>

<div align = "justify">

`/vendor-agnostic --work-order` answers one question: in what order should the open work of `docs/tasks/` be done? It
runs only when the user gives the flag, and it writes nothing. The order goes into the chat, because a saved order goes
stale at the first tick, and the checklists stay the only record of the work.

## Read The Checklists

  1. Read `pending.md`, `gaps.md`, `risks.md`, and `deferred.md` under `docs/tasks/`, those that exist. When none
     exists, say so and stop.
  2. Collect every open item, `- [ ]`. A closed item takes no part.
  3. Note which items wait for another: each item named in the `Blocks` list of an open entry of `deferred.md`, and
     each item whose text says it needs another one first.

## Set Aside

  * **Deferred items.** An item with an open entry in `deferred.md` stays out of the order. Name it with who deferred
    it, why, and since when.
  * **Blocked items.** An item named in the `Blocks` list of an open deferred entry stays out as well. Name it with the
    deferred item it waits for, and the reason that entry gives.
  * **Gaps.** An open gap waits for the owner's decision, so it is a question, not work. Name each one with the options
    it gives, by criticality, then age. Its decision may open a task that joins the order.

## Set The Order

The open tasks and risks that remain make the order. Three rules sort them, and the first rule that tells two items
apart decides:

  1. An item that others wait for comes before them.
  2. Then criticality: `[RED]` → `[YELLOW]` → `[GREEN]`.
  3. Then age: the older date first.

## Write The Answer

Keep it short, in this order, and leave out a part with nothing in it:

  1. **Order**: one numbered line per item, with its criticality, its title, its page and date, and the reason for its
     place when criticality alone does not explain it.
  2. **Deferred**: each deferred item, who deferred it, why, and since when.
  3. **Blocked By Deferred Work**: each blocked item, the deferred item it waits for, and why that one waits.
  4. **Waiting For The Owner**: each open gap, as a question with its options.

</div>

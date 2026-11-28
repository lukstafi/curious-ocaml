(* The interpreters of projects/reactive/game.ml as drivers, for
   programs that are compiled. [signal] is Chapter 12's
   signal_driver; the chapter's effect_driver wraps the [start]
   defined in its text as [effects] wraps Game.start. laws.ml checks
   both against the reference trace. *)
open Display

let signal () : driver =
  let update, output, _ = Game.incremental () in
  {advance = (fun input -> update input; Signal.sample output);
   close = ignore}

let effects () : driver =
  let latest = ref (Game.initial, []) in
  let session =
    Game.start ~publish:(fun snap -> latest := snap)
      ~release:ignore in
  {advance = (fun input -> session.push input; !latest);
   close = session.close}

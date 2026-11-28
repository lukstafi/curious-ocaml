(* The interpreters of projects/reactive/game.ml as drivers, for
   programs that are compiled: Chapter 10's own signal_driver and
   effect_driver wrap the versions defined in its text in the same
   way. laws.ml checks both against the reference trace. *)
open Display

let signal () : driver =
  let update, sample, _ = Game.incremental () in
  {advance = (fun input -> update input; sample ());
   close = ignore}

let effects () : driver =
  let latest = ref (Game.initial, []) in
  let session =
    Game.start ~publish:(fun snap -> latest := snap)
      ~release:ignore in
  {advance = (fun input -> session.push input; !latest);
   close = session.close}

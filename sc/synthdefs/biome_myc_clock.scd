// MYCELIUM's shared pulse clock (milestone 2D): one per MYCELIUM, writing a trigger
// four times per beat to a control bus, so every Pulse organism stays in time with the
// others however the tempo changes. Makes no sound.
SynthDef(\biome_myc_clock, { |clock_bus = 0, gate = 1, tempo = 72|
	var tick = Impulse.kr(Lag.kr(tempo.clip(30, 200), 0.5) / 60 * 4);
	EnvGen.kr(Env.asr(0.01, 1, 0.1), gate, doneAction: Done.freeSelf);
	ReplaceOut.kr(clock_bus, tick);      // a second clock fading out never doubles the ticks
})

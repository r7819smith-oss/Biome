// Stem recording (0.12.20a1): DiskOut for one instrument's stem bus, like biome_record2, and
// it also reports the highest level seen since the take began (running peak of both
// channels, twice a second, as /biome/stem with `id` as the reply id), so BIOME can drop a
// stem that stayed silent and warn about one that reached full scale. Makes no sound: it
// writes to no output bus. Stopped by /n_free; the file is then closed with /b_close.
SynthDef(\biome_stem_rec, { |in_bus = 0, buf = 0, id = 0|
	var sig = In.ar(in_bus, 2);
	DiskOut.ar(buf, sig);
	SendReply.kr(Impulse.kr(2), '/biome/stem', [Peak.ar(sig[0], 0), Peak.ar(sig[1], 0)], id);
})

// Compile every sc/synthdefs/*.scd into a .scsyndef file in the same folder.
// Run with scripts/build_synthdefs.sh. Exits with code 1 if any file fails.
(
var dir = thisProcess.argv[0] ?? { PathName(thisProcess.nowExecutingPath).pathOnly +/+ "synthdefs" };
var failed = false;
(dir +/+ "*.scd").pathMatch.do { |path|
	var def = try { path.load } { |err| err.reportError; nil };
	if (def.isKindOf(SynthDef)) {
		def.writeDefFile(dir);
		("compiled " ++ def.name).postln;
	} {
		("FAILED " ++ path).postln;
		failed = true;
	};
};
0.exit(failed.if(1, 0));
)

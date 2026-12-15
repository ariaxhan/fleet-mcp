Reported by the matra session after upgrading to 9.1.2: two false blocks today, both on text that never ran.

- a guarded keyword inside a git commit message argument
- the same inside an agentdb learn string argument

#175 fixed the heredoc form of this class (bodies that are data are dropped before matching, while bodies fed to a shell are still matched). Quoted string ARGUMENTS are the same class and are not yet covered: describing a destructive operation is not performing one, and a guard that refuses the description teaches people to reword until it shuts up.

Hard constraint, same as #175: narrowing must not open a bypass. "bash -c '<guarded command>'" and "sh -c" style invocations execute their quoted argument and MUST still be matched. The distinguishing signal is the RECEIVING command, not the quoting: an argument to git commit -m, gh issue comment -b, or agentdb learn is data; an argument to a shell or interpreter is code.

Corpus cases required in both directions before this can go green.

Peer note worth keeping: they reworded rather than requesting an override, which is the good outcome. The bad outcome is the habit it builds.
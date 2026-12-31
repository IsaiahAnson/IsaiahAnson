<p>
<picture>
  <source media="(prefers-reduced-motion: reduce) and (max-width: 960px)" srcset="assets/lookout/runpilot-mobile.webp" />
  <source media="(prefers-reduced-motion: reduce)" srcset="assets/lookout/runpilot.webp" />
  <source media="(max-width: 960px)" srcset="assets/lookout/runpilot-mobile.svg" />
  <img src="assets/lookout/runpilot.svg" width="100%" align="top" alt="RunPilot. A helmeted pilot looks toward a mountain beacon under a ringed planet." />
</picture>
</p>

# RunPilot

**AI-assisted playtesting for games and plugins** · Source not public

RunPilot lets an agent play through a bug report, trace what went wrong and repeat the same test after a code change.

## An example playtest

Imagine a player reports that a minimap disappears after they load the next level. Simply launching the game after a fix would miss the step that triggered the bug.

1. **Reproduce it.** Start with the minimap visible, enter the next level and check whether the map returns.
2. **Trace the cause.** Follow what happens to the minimap as one level closes and the next one opens. Identify the first step where the behavior differs from what the player expects.
3. **Verify the fix.** Repeat that same transition with the change in place. Check that the map appears and tracks the player as they move.

This example illustrates the testing process. The specific game and bug are fictional.

## Technology

<p><code>MCP&nbsp;server</code> <code>BepInEx&nbsp;5</code> <code>Python&nbsp;3</code> <code>Windows</code></p>

[← Back to Isaiah’s profile](https://github.com/IsaiahAnson)

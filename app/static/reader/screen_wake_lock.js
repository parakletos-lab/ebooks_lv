(() => {
    const wakeLock = navigator.wakeLock;
    if (!wakeLock) return;

    let pageActive = true;
    let visible = false;
    let cycle = 0;
    let updating = false;
    let sentinel = null;

    async function release() {
        const held = sentinel;
        await held.release();
        if (sentinel === held) sentinel = null;
    }

    async function update() {
        if (updating) return;
        updating = true;
        const started = cycle;

        try {
            if (!visible) {
                if (sentinel) await release();
            } else if (!sentinel) {
                const acquired = await wakeLock.request("screen");
                if (acquired.released) return;
                sentinel = acquired;
                acquired.addEventListener("release", () => {
                    if (sentinel === acquired) sentinel = null;
                }, { once: true });

                // A request can finish after the reader was hidden and shown again.
                if (started !== cycle) await release();
            }
        } catch {
            // Wake lock is optional. Leave the reader usable and retry on return.
        } finally {
            updating = false;
            if (started !== cycle) void update();
        }
    }

    function updateVisibility() {
        const next = pageActive && document.visibilityState === "visible";
        if (next === visible) return;
        visible = next;
        cycle += 1;
        void update();
    }

    document.addEventListener("visibilitychange", updateVisibility);
    window.addEventListener("pagehide", () => {
        pageActive = false;
        updateVisibility();
    });
    window.addEventListener("pageshow", () => {
        pageActive = true;
        updateVisibility();
    });
    updateVisibility();
})();

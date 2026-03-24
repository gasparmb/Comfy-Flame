import { app } from "../../scripts/app.js";

app.registerExtension({
    name: "Flame.Preview",
    async beforeRegisterNodeDef(nodeType, nodeData, app) {
        if (nodeData.name === "FlameLoad") {
            const onNodeCreated = nodeType.prototype.onNodeCreated;
            nodeType.prototype.onNodeCreated = function () {
                const ret = onNodeCreated ? onNodeCreated.apply(this, arguments) : undefined;

                // Remove any DOM widget added by ComfyUI for IMAGE output
                if (this.widgets) {
                    for (let i = this.widgets.length - 1; i >= 0; i--) {
                        if (this.widgets[i].element) {
                            this.widgets.splice(i, 1);
                        }
                    }
                }

                const container = document.createElement("div");
                container.style.cssText = "width:100%;display:flex;flex-direction:column;align-items:center;background:#1a1a1a;border-radius:4px;padding:6px;box-sizing:border-box;";

                this.addDOMWidget("flame_preview", "div", container);

                this.updatePreview = async () => {
                    const autoWidget = this.widgets?.find(w => w.name === "auto_load_latest");
                    const folderWidget = this.widgets?.find(w => w.name === "folder");

                    let folder = folderWidget?.value || "";

                    if (autoWidget?.value === true) {
                        try {
                            const r = await fetch("/flame/folders");
                            if (r.ok) {
                                const d = await r.json();
                                if (d.folders && d.folders.length > 0) folder = d.folders[0];
                            }
                        } catch(e) {}
                    }

                    if (!folder) {
                        container.innerHTML = "";
                        return;
                    }

                    try {
                        const r = await fetch(`/flame/folder_images?folder=${encodeURIComponent(folder)}&max_frames=1`);
                        if (!r.ok) throw new Error("not found");
                        const data = await r.json();

                        container.innerHTML = `
                            <div style="color:#aaa;font-size:11px;margin-bottom:4px;width:100%;text-align:center;">
                                ${folder} — ${data.total_frames} frames
                            </div>
                            <img src="/flame/preview_thumb?folder=${encodeURIComponent(folder)}&index=0"
                                 style="width:100%;height:auto;border-radius:4px;object-fit:contain;display:block;"
                                 onerror="this.style.display='none'"/>
                        `;
                    } catch(e) {
                        container.innerHTML = "";
                    }
                };

                // Update preview on widget changes
                const folderWidget = this.widgets?.find(w => w.name === "folder");
                if (folderWidget) {
                    const orig = folderWidget.callback;
                    folderWidget.callback = function(...args) {
                        if (orig) orig.apply(this, args);
                        setTimeout(() => this.updatePreview(), 100);
                    }.bind(this);
                }

                const autoWidget = this.widgets?.find(w => w.name === "auto_load_latest");
                if (autoWidget) {
                    const orig = autoWidget.callback;
                    autoWidget.callback = function(...args) {
                        if (orig) orig.apply(this, args);
                        setTimeout(() => this.updatePreview(), 100);
                    }.bind(this);
                }

                // Prevent execution from adding a second preview
                const onExecuted = nodeType.prototype.onExecuted;
                this.onExecuted = function(message) {
                    const msg = Object.assign({}, message);
                    delete msg.images;
                    if (onExecuted) onExecuted.call(this, msg);
                };

                setTimeout(() => this.updatePreview(), 500);

                return ret;
            };
        }
    }
});

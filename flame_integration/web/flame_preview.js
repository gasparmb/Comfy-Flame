import { app } from "../../scripts/app.js";

app.registerExtension({
    name: "Flame.Preview",
    async beforeRegisterNodeDef(nodeType, nodeData, app) {
        if (nodeData.name === "FlameLoad") {
            const onNodeCreated = nodeType.prototype.onNodeCreated;
            nodeType.prototype.onNodeCreated = function () {
                const ret = onNodeCreated ? onNodeCreated.apply(this, arguments) : undefined;

                const previewWidget = this.addDOMWidget("preview", "div", document.createElement("div"));
                previewWidget.element.style.width = "100%";
                previewWidget.element.style.minHeight = "150px";
                previewWidget.element.style.display = "flex";
                previewWidget.element.style.flexDirection = "column";
                previewWidget.element.style.alignItems = "center";
                previewWidget.element.style.backgroundColor = "#1a1a1a";
                previewWidget.element.style.borderRadius = "4px";
                previewWidget.element.style.padding = "8px";
                previewWidget.element.innerHTML = '<div style="color: #666;">Loading preview...</div>';

                let intervalId = null;

                this.updatePreview = async () => {
                    const autoWidget = this.widgets.find(w => w.name === "auto_load_latest");
                    const folderWidget = this.widgets.find(w => w.name === "folder");
                    
                    let folder = folderWidget?.value;
                    
                    // Si auto mode, on prend le premier (le plus récent)
                    if (autoWidget?.value === true) {
                        const options = folderWidget?.options?.values;
                        if (options && options.length > 0) {
                            folder = options[0];
                        }
                    }
                    
                    if (!folder || folder === "") {
                        previewWidget.element.innerHTML = '<div style="color: #666;">No folder selected</div>';
                        return;
                    }

                    try {
                        const resp = await fetch(`/flame/folder_images?folder=${encodeURIComponent(folder)}&max_frames=20`);
                        if (!resp.ok) throw new Error('Failed to load');
                        
                        const data = await resp.json();
                        
                        if (intervalId) clearInterval(intervalId);
                        
                        previewWidget.element.innerHTML = `
                            <div style="color: #aaa; font-size: 11px; margin-bottom: 4px;">
                                ${folder} - ${data.total_frames} frames
                            </div>
                            <img id="flame_img_${this.id}" 
                                 style="max-width: 100%; max-height: 200px; border-radius: 4px; object-fit: contain;"/>
                        `;

                        const img = previewWidget.element.querySelector("img");
                        let currentFrame = 0;

                        const showFrame = () => {
                            if (data.images && data.images.length > 0) {
                                const filename = data.images[currentFrame];
                                img.src = `/view?filename=${encodeURIComponent(filename)}&subfolder=${encodeURIComponent(data.subfolder)}&type=input`;
                                currentFrame = (currentFrame + 1) % data.images.length;
                            }
                        };

                        showFrame();
                        intervalId = setInterval(showFrame, 200);

                    } catch (e) {
                        console.error("Flame preview error:", e);
                        previewWidget.element.innerHTML = '<div style="color: #888;">Preview unavailable</div>';
                    }
                };

                // Update preview when folder OR auto_load_latest changes
                const folderWidget = this.widgets.find(w => w.name === "folder");
                if (folderWidget) {
                    const originalCallback = folderWidget.callback;
                    folderWidget.callback = function(...args) {
                        if (originalCallback) originalCallback.apply(this, args);
                        setTimeout(() => this.updatePreview(), 100);
                    }.bind(this);
                }
                
                const autoWidget = this.widgets.find(w => w.name === "auto_load_latest");
                if (autoWidget) {
                    const originalCallback = autoWidget.callback;
                    autoWidget.callback = function(...args) {
                        if (originalCallback) originalCallback.apply(this, args);
                        setTimeout(() => this.updatePreview(), 100);
                    }.bind(this);
                }

                // Initial preview
                setTimeout(() => this.updatePreview(), 500);

                return ret;
            };
        }
    }
});

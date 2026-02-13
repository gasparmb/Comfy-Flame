import { app } from "../../../scripts/app.js";
import { api } from "../../../scripts/api.js";

function chainCallback(object, property, callback) {
    if (property in object && object[property]) {
        const callback_orig = object[property];
        object[property] = function () {
            const r = callback_orig.apply(this, arguments);
            callback.apply(this, arguments);
            return r;
        };
    } else {
        object[property] = callback;
    }
}

function fitHeight(node) {
    node.setSize([node.size[0], node.computeSize([node.size[0], node.size[1]])[1]]);
    node.graph?.setDirtyCanvas(true);
}

app.registerExtension({
    name: "FlameIntegration.Preview",

    async beforeRegisterNodeDef(nodeType, nodeData, app) {
        if (nodeData.name !== "FlameLoad") return;

        chainCallback(nodeType.prototype, "onNodeCreated", function () {
            const node = this;

            // ---- Slideshow state ----
            let frames = [];           // Array of preloaded Image objects
            let frameNames = [];       // Original filenames
            let currentFrame = 0;
            let intervalId = null;
            let isPlaying = true;
            let totalFramesInFolder = 0;
            let previewFrameCount = 0;
            let loadedCount = 0;
            let currentSubfolder = "";
            const FPS = 8;

            // ---- DOM elements ----
            const container = document.createElement("div");
            container.style.width = "100%";
            container.style.background = "#1a1a1a";
            container.style.borderRadius = "4px";
            container.style.overflow = "hidden";
            container.style.display = "flex";
            container.style.flexDirection = "column";
            container.style.alignItems = "center";
            container.style.position = "relative";
            container.style.cursor = "pointer";
            container.style.userSelect = "none";

            const imgEl = document.createElement("img");
            imgEl.style.width = "100%";
            imgEl.style.display = "none";
            imgEl.draggable = false;

            // Overlay: frame counter (top-right)
            const counterEl = document.createElement("div");
            counterEl.style.position = "absolute";
            counterEl.style.top = "6px";
            counterEl.style.right = "6px";
            counterEl.style.background = "rgba(0,0,0,0.65)";
            counterEl.style.color = "#fff";
            counterEl.style.fontSize = "11px";
            counterEl.style.fontFamily = "monospace";
            counterEl.style.padding = "2px 6px";
            counterEl.style.borderRadius = "3px";
            counterEl.style.pointerEvents = "none";
            counterEl.style.display = "none";

            // Overlay: play/pause icon (center)
            const playPauseEl = document.createElement("div");
            playPauseEl.style.position = "absolute";
            playPauseEl.style.top = "50%";
            playPauseEl.style.left = "50%";
            playPauseEl.style.transform = "translate(-50%, -50%)";
            playPauseEl.style.background = "rgba(0,0,0,0.5)";
            playPauseEl.style.color = "#fff";
            playPauseEl.style.fontSize = "28px";
            playPauseEl.style.width = "48px";
            playPauseEl.style.height = "48px";
            playPauseEl.style.borderRadius = "50%";
            playPauseEl.style.display = "none";
            playPauseEl.style.alignItems = "center";
            playPauseEl.style.justifyContent = "center";
            playPauseEl.style.pointerEvents = "none";
            playPauseEl.style.transition = "opacity 0.3s";
            playPauseEl.style.opacity = "0";
            playPauseEl.textContent = "\u23F8"; // pause icon

            // Info bar below image
            const infoEl = document.createElement("div");
            infoEl.style.color = "#aaa";
            infoEl.style.fontSize = "11px";
            infoEl.style.padding = "4px 8px";
            infoEl.style.textAlign = "center";
            infoEl.style.display = "none";
            infoEl.style.width = "100%";
            infoEl.style.boxSizing = "border-box";

            // Progress bar
            const progressBar = document.createElement("div");
            progressBar.style.width = "100%";
            progressBar.style.height = "3px";
            progressBar.style.background = "#333";
            progressBar.style.display = "none";

            const progressFill = document.createElement("div");
            progressFill.style.height = "100%";
            progressFill.style.background = "#4a9eff";
            progressFill.style.width = "0%";
            progressFill.style.transition = "width 0.1s linear";
            progressBar.appendChild(progressFill);

            container.appendChild(imgEl);
            container.appendChild(counterEl);
            container.appendChild(playPauseEl);
            container.appendChild(progressBar);
            container.appendChild(infoEl);

            // ---- Widget registration ----
            const previewWidget = node.addDOMWidget(
                "flame_preview",
                "preview",
                container,
                {
                    serialize: false,
                    hideOnZoom: false,
                    getValue() { return container.value; },
                    setValue(v) { container.value = v; },
                }
            );

            previewWidget.computeSize = function (width) {
                if (this.aspectRatio && imgEl.style.display !== "none") {
                    let height = (node.size[0] - 20) / this.aspectRatio + 10;
                    if (!(height > 0)) height = 0;
                    return [width, height + 36]; // +36 for progress bar + info
                }
                return [width, -4];
            };

            // Forward mouse events to canvas
            for (const evtName of ["contextmenu", "mousewheel", "pointermove"]) {
                container.addEventListener(evtName, (e) => {
                    e.preventDefault();
                    const handlerMap = {
                        "contextmenu": "_mousedown_callback",
                        "mousewheel": "_mousewheel_callback",
                        "pointermove": "_mousemove_callback",
                    };
                    const handler = app.canvas[handlerMap[evtName]];
                    if (handler) handler.call(app.canvas, e);
                }, true);
            }

            // ---- Play / Pause on click ----
            container.addEventListener("pointerdown", (e) => {
                if (frames.length <= 1) {
                    // Single frame, forward to canvas
                    e.preventDefault();
                    const handler = app.canvas["_mousedown_callback"];
                    if (handler) handler.call(app.canvas, e);
                    return;
                }

                e.preventDefault();
                e.stopPropagation();

                if (isPlaying) {
                    stopSlideshow();
                    isPlaying = false;
                    flashPlayPause("\u25B6"); // play icon
                } else {
                    startSlideshow();
                    isPlaying = true;
                    flashPlayPause("\u23F8"); // pause icon
                }
            }, true);

            container.addEventListener("pointerup", (e) => {
                if (frames.length > 1) {
                    e.preventDefault();
                    e.stopPropagation();
                }
            }, true);

            function flashPlayPause(icon) {
                playPauseEl.textContent = icon;
                playPauseEl.style.display = "flex";
                playPauseEl.style.opacity = "1";
                setTimeout(() => {
                    playPauseEl.style.opacity = "0";
                    setTimeout(() => {
                        playPauseEl.style.display = "none";
                    }, 300);
                }, 400);
            }

            // ---- Slideshow engine ----
            function showFrame(index) {
                if (index < 0 || index >= frames.length || !frames[index]?.complete) return;
                imgEl.src = frames[index].src;
                currentFrame = index;
                updateCounter();
                updateProgress();
            }

            function nextFrame() {
                if (frames.length === 0) return;
                let next = currentFrame + 1;
                if (next >= frames.length) next = 0;
                showFrame(next);
            }

            function startSlideshow() {
                if (intervalId) clearInterval(intervalId);
                if (frames.length <= 1) return;
                intervalId = setInterval(nextFrame, 1000 / FPS);
            }

            function stopSlideshow() {
                if (intervalId) {
                    clearInterval(intervalId);
                    intervalId = null;
                }
            }

            function updateCounter() {
                if (frames.length === 0) {
                    counterEl.style.display = "none";
                    return;
                }
                counterEl.textContent = `${currentFrame + 1} / ${previewFrameCount}`;
                counterEl.style.display = "block";
            }

            function updateProgress() {
                if (frames.length <= 1) {
                    progressBar.style.display = "none";
                    return;
                }
                progressBar.style.display = "block";
                const pct = ((currentFrame) / (frames.length - 1)) * 100;
                progressFill.style.width = `${pct}%`;
            }

            function cleanup() {
                stopSlideshow();
                frames = [];
                frameNames = [];
                currentFrame = 0;
                loadedCount = 0;
                totalFramesInFolder = 0;
                previewFrameCount = 0;
                isPlaying = true;
                currentSubfolder = "";
                imgEl.style.display = "none";
                imgEl.src = "";
                counterEl.style.display = "none";
                progressBar.style.display = "none";
                infoEl.style.display = "none";
                previewWidget.aspectRatio = null;
                fitHeight(node);
            }

            // ---- Main update function ----
            async function updatePreview(folderName) {
                cleanup();

                if (!folderName || folderName === "No folders") return;

                try {
                    const resp = await api.fetchApi(
                        `/flame/folder_images?folder=${encodeURIComponent(folderName)}&max_frames=50`
                    );
                    if (!resp.ok) return;
                    const data = await resp.json();

                    if (!data.images || data.images.length === 0) return;

                    currentSubfolder = data.subfolder;
                    totalFramesInFolder = data.total_frames;
                    previewFrameCount = data.preview_frames;
                    frameNames = data.images;

                    infoEl.textContent = `${data.subfolder} \u2014 Loading...`;
                    infoEl.style.display = "block";

                    // Preload all frames
                    const preloadedFrames = new Array(frameNames.length);
                    let firstShown = false;

                    frameNames.forEach((filename, i) => {
                        const img = new Image();
                        img.src = api.apiURL(
                            `/view?filename=${encodeURIComponent(filename)}&type=input&subfolder=${encodeURIComponent(data.subfolder)}&preview=webp;60`
                        );
                        img.onload = () => {
                            preloadedFrames[i] = img;
                            loadedCount++;

                            // Show first frame immediately
                            if (!firstShown && i === 0) {
                                firstShown = true;
                                frames = preloadedFrames;
                                previewWidget.aspectRatio = img.naturalWidth / img.naturalHeight;
                                imgEl.src = img.src;
                                imgEl.style.display = "block";
                                fitHeight(node);
                                updateCounter();
                            }

                            // Update loading info
                            infoEl.textContent = `${data.subfolder} \u2014 ${totalFramesInFolder} frames (${loadedCount}/${previewFrameCount} loaded)`;

                            // Start slideshow when enough frames loaded
                            if (loadedCount >= Math.min(3, previewFrameCount) && isPlaying && !intervalId) {
                                frames = preloadedFrames;
                                startSlideshow();
                            }

                            // All loaded
                            if (loadedCount === previewFrameCount) {
                                frames = preloadedFrames;
                                infoEl.textContent = `${data.subfolder} \u2014 ${totalFramesInFolder} frames total`;
                            }
                        };
                        img.onerror = () => {
                            console.warn(`[Flame Preview] Failed to load: ${filename}`);
                            loadedCount++;
                        };
                    });

                } catch (e) {
                    console.warn("[Flame Preview]", e);
                    cleanup();
                }
            }

            // ---- First frame load (for aspect ratio) ----
            imgEl.onload = () => {
                if (!previewWidget.aspectRatio) {
                    previewWidget.aspectRatio = imgEl.naturalWidth / imgEl.naturalHeight;
                }
                imgEl.style.display = "block";
                fitHeight(node);
            };

            imgEl.onerror = () => {
                // Don't cleanup entirely on single frame error during slideshow
                if (frames.length === 0) {
                    cleanup();
                }
            };

            // ---- Hook manual_folder widget ----
            const hookFolderWidget = () => {
                const folderWidget = node.widgets?.find(
                    (w) => w.name === "manual_folder"
                );
                if (folderWidget) {
                    chainCallback(folderWidget, "callback", function () {
                        updatePreview(folderWidget.value);
                    });
                    // Show initial preview
                    if (folderWidget.value && folderWidget.value !== "No folders") {
                        updatePreview(folderWidget.value);
                    }
                }
            };

            hookFolderWidget();

            // ---- Cleanup on node removal ----
            chainCallback(node, "onRemoved", function () {
                cleanup();
            });
        });
    },
});

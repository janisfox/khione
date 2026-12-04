# Khione

A 3D engine written in Neyuki, shaped like Roblox: you build a tree of
objects with properties, and the engine draws it -- the world in 3D, and a
ScreenGui HUD over it, drawn with [`@janis/frost`](https://neyuki.cc/packages/@janis/frost).

```sh
neyuki pkg add @janis/khione
```

```lua
local khione = require("@pkg/janis/khione")
local game = khione.new({ title = "My Game" })

khione.Instance.new("Part", {
    Size = khione.Vector3.new(8, 1, 8),
    CFrame = khione.CFrame.new(0, -2, -12),
    Color = khione.Color3.fromHex("#4a7c59"),
    Parent = game.Workspace
})

local hud = khione.Instance.new("ScreenGui", { Parent = game.PlayerGui })
local play = khione.Instance.new("TextButton", {
    Text = "Play",
    AnchorPoint = khione.Vector2.new(0.5, 0.5),
    Position = khione.UDim2.fromScale(0.5, 0.5),
    Size = khione.UDim2.fromOffset(160, 48),
    Parent = hud
})
play.Activated:Connect(function() hud.Enabled = false end)
```

Needs a GPU adapter (`gpu.isAvailable()`); `khione.new` returns nil, after
saying why, when there is none.

```bash
neyuki run example.nyk                          # the demo scene and HUD
neyuki run example.nyk --shot shot.png.base64   # one frame, no window
neyuki run engine/_test_all.nyk                 # 319 checks
```

To work on the package itself, link it and frost into its own
`neyuki_packages/` so `require("@pkg/janis/khione/...")` resolves without
installing it:

```sh
mkdir -p neyuki_packages/janis
ln -sfn "$(pwd)" neyuki_packages/janis/khione
ln -sfn /path/to/frost neyuki_packages/janis/frost   # or: neyuki pkg install
```

## How it is put together

Each layer knows only about the ones below it.

| File | What it is |
| --- | --- |
| `engine/vector3.nyk` | Immutable `Vector3`. Operators, `Magnitude`, `Unit`, `Dot`, `Cross`. |
| `engine/vector2.nyk` | Immutable `Vector2`, in screen pixels, +Y down. |
| `engine/udim.nyk` | `UDim` and `UDim2`: GUI lengths as `Scale * parent + Offset`. |
| `engine/color3.nyk` | Immutable `Color3`. sRGB-encoded, `fromHex`, `fromRGB`, `fromHSV`. |
| `engine/cframe.nyk` | `CFrame`: a position and an orientation. The key type. |
| `engine/matrix4.nyk` | Column-major 4x4 matrices, the form the GPU reads. |
| `engine/signal.nyk` | Events: `Connect`, `Once`, `Wait`, `Disconnect`. |
| `engine/instance.nyk` | The tree, the property system, the class system. |
| `engine/services.nyk` | `RunService` (the frame clock), `UserInputService`. |
| `engine/gui.nyk` | `PlayerGui`, `ScreenGui`, `Frame`, `TextLabel`, `TextButton`, `ImageLabel`, `ImageButton`, `UICorner`, `UIStroke`, `UIPadding`, `UIListLayout`; their layout and mouse routing. No GPU. |
| `engine/classes.nyk` | `Part`, `Model`, `Camera`, `Lighting`, `Workspace`, `DataModel`. |
| `engine/renderer.nyk` | Walks the Workspace and draws it. |
| `engine/guirenderer.nyk` | Draws the laid-out PlayerGui with frost, into the renderer's frame. |
| `engine/screenshot.nyk` | Encodes a frame as PNG. |
| `main.nyk` | The window, the frame loop, the public names. The package entry. |
| `example.nyk` | The demo scene and HUD. |

Every layer has a `engine/_test_*.nyk` beside it; `_test_gui.nyk` covers
both GUI files.

## The world

`khione.new()` returns a **DataModel** — the root of the tree — so
`game.Workspace`, `game.Lighting` and `game:GetService("RunService")` are
ordinary lookups in it. Nothing is drawn unless it is under the Workspace,
which means parenting to `nil` takes a thing out of the world without
destroying it.

```
game (DataModel)
  Workspace          <- what the renderer draws
    Camera           <- game.Workspace.CurrentCamera
  Lighting           <- one directional sun plus ambient
  RunService         <- PreRender, Heartbeat
  UserInputService   <- InputBegan, InputEnded, InputChanged
  PlayerGui          <- what is on screen over the world
    ScreenGui
      Frame, TextLabel, TextButton, ImageLabel, ImageButton, ...
```

A `Part` has `Size`, `CFrame`, `Color`, `Material`, `Transparency`,
`Anchored`, `CanCollide` and `Visible`, plus `Position`, `Orientation`,
`LookVector`, `RightVector` and `UpVector` derived from its `CFrame`.
Assigning something of the wrong type raises at the assignment, and so does
a misspelled property name — use `:SetAttribute` for your own data.

```lua
run.PreRender:Connect(function(dt)      -- move things
    part.CFrame = part.CFrame * khione.CFrame.fromEulerAnglesXYZ(0, dt, 0)
end)

run.Heartbeat:Connect(function(dt) end) -- react to things
```

## The interface

Everything under `game.PlayerGui` is drawn over the world. Khione has no
Players, so there is no StarterGui to copy from: PlayerGui is the one
player's screen, and `game:GetService("PlayerGui")` finds it too.

| class | |
| --- | --- |
| `ScreenGui` | A layer covering the window. `Enabled`, `DisplayOrder` (higher on top). |
| `Frame` | A box. |
| `TextLabel`, `TextButton` | A box with text. |
| `ImageLabel`, `ImageButton` | A box with an image. |
| `UICorner` | Rounds its parent. `CornerRadius` is a `UDim` of the shorter side. |
| `UIStroke` | Outlines its parent's text (`ApplyStrokeMode = "Contextual"`, on text objects) or box (`"Border"`), outside the edge. `Color`, `Thickness`, `Transparency`. |
| `UIPadding` | Insets its parent's content: children and text. `PaddingTop`, `PaddingBottom`, `PaddingLeft`, `PaddingRight`. |
| `UIListLayout` | Stacks its parent's visible GuiObject children in a column or a row, ignoring their `Position` and `AnchorPoint`. `FillDirection` (`Vertical`, `Horizontal`), `Padding` (a `UDim`; scale is of the content box along the fill direction), `SortOrder` (`LayoutOrder`, `Name`; ties keep child order), `HorizontalAlignment`, `VerticalAlignment`, and the read-only `AbsoluteContentSize`. Children of a Folder are not stacked. |

Every GuiObject has `Position` and `Size` (`UDim2`), `AnchorPoint`
(`Vector2`, which point of the box `Position` places), `Rotation` (degrees,
clockwise, carried down to descendants), `BackgroundColor3`,
`BackgroundTransparency`, `Visible`, `ZIndex`, `ClipsDescendants` and
`Active`, `LayoutOrder` (for `UIListLayout`), plus the read-only `AbsolutePosition`, `AbsoluteSize` and
`AbsoluteRotation` of the last frame drawn. Folders inside a ScreenGui are
looked through.

Text objects have `Text`, `TextColor3`, `TextSize`, `TextTransparency`,
`TextXAlignment` (`Left`, `Center`, `Right`), `TextYAlignment` (`Top`,
`Center`, `Bottom`), `TextWrapped`, `TextTruncate` (`None`, `AtEnd`),
`TextStrokeColor3`, `TextStrokeTransparency`, `LineHeight` and `Font` (a
`ui.loadFont` / `ui.systemFont` font, or nil for Noto Sans).

Image objects have `Image` (a file path, or an `Image` or `Canvas` already
in memory, so a script can show something it drew), `ImageColor3`,
`ImageTransparency`, `ScaleType` (`Stretch`, `Fit`, `Crop`),
`ImageRectOffset` and `ImageRectSize` for sprite sheets, and `ResampleMode`
(`Default`, `Pixelated`).

### The mouse

Every GuiObject fires `MouseEnter` and `MouseLeave`. Buttons also fire
`MouseButton1Down`, `MouseButton1Up`, `MouseButton1Click`, the same for
button 2, and `Activated(input, clickCount)` -- the one to use, which fires
once per click and not when the press is dragged off the button. Buttons
darken while hovered and pressed unless `AutoButtonColor = false`.

An `Active` object (buttons are, frames are not by default) takes the
click, and UserInputService reports it with `gameProcessedEvent` true, as
Roblox does. Check it so world controls ignore clicks on the HUD:

```lua
input.InputBegan:Connect(function(event, processed)
    if processed then return end
    -- a click on the world
end)
```

### How it is drawn

`engine/gui.nyk` lays the tree out into screen boxes every frame, after
PreRender, so the HUD shows the frame's final state. `engine/guirenderer.nyk`
turns them into frost calls, and the renderer draws them into its own frame
just before finishing it: one frame per step, the GUI on top. Text and
rounded corners are rasterized once and cached, so a HUD that only moves,
fades or recolours does no CPU drawing; text that changes is redrawn, so
update a counter twice a second rather than every frame.

## Conventions

Taken from `@nyk/gpu` so nothing has to be flipped anywhere:

- World space is **right-handed**, +Y up, looking down **-Z**.
- Clip depth is **0..1** (Direct3D/Metal), not OpenGL's -1..1.
- Matrices are **column-major**, so `clip = projection * view * model`.
- Front faces are **counter-clockwise**; `cull = "back"` keeps them.
- `Size` is the **full** extent, not the half-extent.
- Colours are **sRGB-encoded**; the shader converts to linear to light and
  back on the way out.

## How a frame is drawn

One unit cube is uploaded once. Every Part is that same cube with a
different matrix, and the per-part data lives in a uniform **array** indexed
by `@builtin(instance_index)` — so the whole Workspace is one instanced draw
per 512 parts, plus one for the transparent pass.

It has to work that way. `buffer:write` is `queue.write_buffer`, and queue
writes are ordered *before* the command buffer the draws are recorded into,
so the obvious design — write one matrix, draw, repeat — makes every part
render with the *last* part's transform. No error, just one box where there
should be fifty. Hence one buffer per batch, never two writes to one buffer
in a frame.

Per-part data is 96 bytes: a `mat4x4` model matrix, a colour, and three
reciprocals. The normal matrix is not sent — it is the inverse transpose of
the model matrix, and since `model3x3 = R * S`, its column *j* is just the
model's column *j* over `scale_j` squared. The shader reconstructs it.

## Known limits

- **No physics.** `Anchored`, `CanCollide`, `Velocity` and `Workspace.Gravity`
  are stored and validated, but nothing simulates yet.
- **Boxes only.** `Part.Shape` accepts `"Block"`; no spheres, wedges or
  meshes.
- **No frustum culling.** Every visible part is written and drawn, whether
  or not it is on screen.
- **No shadows**, and a single directional light.
- **Transparent parts write depth**, because `@nyk/gpu` ties the depth
  test and the depth write together. Sorting back to front covers most of
  it; intersecting transparent surfaces will be wrong.
- **GUI: one layout, no text input.** `UIListLayout` has no `Wraps` or
  flex sizing; no `UIGridLayout`,
  `UIScale`, `TextScaled`, `TextBox` or `ScrollingFrame` yet; only Roblox's
  "Sibling" ZIndexBehavior; `ClipsDescendants` is ignored on a rotated box;
  `UICorner` rounds backgrounds and borders, not images.
- **The GUI needs the built-in renderer.** It shares its frame, so with
  `renderer = false` there is no GUI either.
- **Screenshots come out base64-encoded.** Neyuki's `fs.write` takes a
  string, and a Neyuki string is text, not bytes — 256 arbitrary bytes
  become 512 characters. Until `fs.write` accepts a `buffer`, a real `.png`
  needs `certutil -decode` or `base64 -d`.

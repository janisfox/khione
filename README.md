# Khione

A 3D engine written in Neyuki, shaped like Roblox: you build a tree of
objects with properties, and the engine simulates and draws it -- parts
that fall, collide and hinge; a sun, lights and ray-traced shadows; a
ScreenGui interface over it, drawn with [`@janis/frost`](https://neyuki.cc/packages/@janis/frost);
a player character that walks and jumps. It opens and saves Roblox places
and models (`.rbxl`, `.rbxlx`, `.rbxm`, `.rbxmx`).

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
neyuki run tools/view.nyk level.rbxl            # look around a Roblox place
neyuki run tools/view.nyk level.rbxl --play     # ... or walk around it
neyuki run engine/_test_all.nyk                 # 704 checks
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
| `engine/brickcolor.nyk` | `BrickColor`, Roblox's named palette. |
| `engine/sequence.nyk` | `ColorSequence`, `NumberSequence`, `NumberRange`. |
| `engine/physicalproperties.nyk` | `PhysicalProperties`: density, friction, elasticity. |
| `engine/cframe.nyk` | `CFrame`: a position and an orientation. The key type. |
| `engine/matrix4.nyk` | Column-major 4x4 matrices, the form the GPU reads. |
| `engine/signal.nyk` | Events: `Connect`, `Once`, `Wait`, `Disconnect`. |
| `engine/enum.nyk` | `Enum.Material.Neon` and friends, as the strings properties take. |
| `engine/instance.nyk` | The tree, the property system, the class system, attributes, tags. |
| `engine/services.nyk` | `RunService` (the frame clock), `UserInputService`. |
| `engine/classes.nyk` | `Part` and the other parts, `Model`, `Camera`, `Lighting`, `Workspace`, `DataModel`. |
| `engine/shapes.nyk` | Block, Ball, Cylinder, Wedge, CornerWedge: hulls for physics, meshes for drawing. |
| `engine/materials.nyk` | Every Roblox material: weight, grip, bounce, shine and surface pattern. |
| `engine/joints.nyk` | Welds, Motor6D, hinges, ropes, springs, forces and movers. |
| `engine/physics.nyk` | The rigid-body simulation, raycasts and spatial queries. |
| `engine/environment.nyk` | Point, spot and surface lights; `Sky`, `Atmosphere`, `Clouds`; post effects. |
| `engine/character.nyk` | `Players`, `Player`, `Humanoid`: characters, their controls and the follow camera. |
| `engine/tween.nyk` | `TweenService`, `TweenInfo`, `Debris`. |
| `engine/misc.nyk` | Value objects, scripts, storage services, decals, sounds, effects: kept as data. |
| `engine/gui.nyk` | Every GUI class; layout, text editing and mouse routing. No GPU. |
| `engine/renderer.nyk`, `engine/shaders.nyk` | Walks the Workspace and draws it; the WGSL. |
| `engine/guirenderer.nyk` | Draws the laid-out PlayerGui with frost, into the renderer's frame. |
| `engine/screenshot.nyk` | Encodes a frame as PNG. |
| `engine/rbx/` | Roblox files: the binary and XML formats, LZ4 and zstd, attributes, import and export. |
| `main.nyk` | The window, the frame loop, the public names. The package entry. |
| `example.nyk` | The demo scene and HUD. |
| `tools/view.nyk` | Opens a Roblox place or model in a window, to look at or play. |

The tests are `engine/_test_*.nyk`, one suite per area (`math`,
`transform`, `instance`, `render`, `gui`, `physics`, `rbx`, `character`);
`_test_all.nyk` runs each in its own process. All but `render` run without
a window.

## The world

`khione.new()` returns a **DataModel** — the root of the tree — so
`game.Workspace`, `game.Lighting` and `game:GetService("RunService")` are
ordinary lookups in it. Nothing is drawn unless it is under the Workspace,
which means parenting to `nil` takes a thing out of the world without
destroying it.

```
game (DataModel)
  Workspace          <- what is simulated and drawn
    Camera           <- game.Workspace.CurrentCamera
  Lighting           <- the sun and moon (ClockTime), ambient, fog, Sky
  RunService         <- PreRender, Stepped, PostSimulation, Heartbeat
  UserInputService   <- InputBegan, InputEnded, InputChanged
  PlayerGui          <- what is on screen over the world
    ScreenGui
      Frame, TextLabel, TextButton, TextBox, ScrollingFrame, ...
  Players            <- made on demand: game:GetService("Players")
    Player           <- Players.LocalPlayer
```

A `Part` has `Size`, `CFrame`, `Color`, `Material`, `Transparency`,
`Reflectance`, `Shape` (`Block`, `Ball`, `Cylinder`, `Wedge`,
`CornerWedge`), `Anchored`, `CanCollide`, `CanTouch`, `CanQuery`,
`CastShadow`, `Massless`, `CollisionGroup`, `CustomPhysicalProperties`,
`AssemblyLinearVelocity` and `AssemblyAngularVelocity`, plus `Position`,
`Orientation`, `LookVector`, `RightVector` and `UpVector` derived from its
`CFrame`. `WedgePart`, `CornerWedgePart`, `TrussPart`, `SpawnLocation`,
`Seat`, `MeshPart` and `UnionOperation` are parts too. Assigning something
of the wrong type raises at the assignment, and so does a misspelled
property name — use `:SetAttribute` for your own data, and
`CollectionService` tags to mark things.

A Khione `Part` is **Anchored by default**, unlike Roblox's: a scene built
in code stays where it was put until you let it fall. Imported places keep
Roblox's default.

```lua
run.PreRender:Connect(function(dt)      -- move things
    part.CFrame = part.CFrame * khione.CFrame.fromEulerAnglesXYZ(0, dt, 0)
end)

run.Heartbeat:Connect(function(dt) end) -- react to things
```

`TweenService:Create(part, TweenInfo.new(2, "Quad", "Out"), { CFrame = target })`
animates any number, vector, colour, CFrame or UDim2 property, and
`Debris:AddItem(thing, 3)` destroys it later.

## Physics

Every part that is not Anchored falls under `Workspace.Gravity` (196.2, as
in Roblox), collides, bounces and slides by its material, and comes to rest
and sleeps. Parts joined by welds move as one assembly. The step runs at
240 Hz in fixed substeps (`Workspace.PhysicsSubsteps` per frame), so
nothing depends on the frame rate; it runs between `PreSimulation` and
`PostSimulation`, or by hand with `Workspace:StepPhysics(dt)`.

- **Shapes** collide as what they look like: boxes, wedges and corner
  wedges as convex hulls (separating axes, with up to four contact points
  per pair so a box rests flat), balls and cylinders round.
- **Joints and constraints**: `WeldConstraint`, `Weld`, `Motor6D`,
  `BallSocketConstraint`, `HingeConstraint` (with a motor or a servo),
  `RopeConstraint`, `RodConstraint`, `SpringConstraint`.
- **Movers**: `VectorForce`, `Torque`, `LinearVelocity`, `AngularVelocity`,
  `AlignPosition`, `AlignOrientation`, and the legacy `BodyVelocity`,
  `BodyPosition`, `BodyGyro`, `BodyForce`, `BodyAngularVelocity`.
- **Impulses and mass**: `ApplyImpulse`, `ApplyImpulseAtPosition`,
  `ApplyAngularImpulse`, `GetMass`, `AssemblyMass`, `GetConnectedParts`.
- **Queries**: `Workspace:Raycast`, `Spherecast`, `GetPartsInPart`,
  `GetPartBoundsInBox`, `GetPartBoundsInRadius`, with `RaycastParams` and
  `OverlapParams`; `Touched` and `TouchEnded`; collision groups through
  `PhysicsService`.
- Setting a moving part's `CFrame` teleports it and setting its velocity
  relaunches it, as in Roblox. Parts that fall below
  `Workspace.FallenPartsDestroyHeight` are destroyed.

## Characters

```lua
local player = game:GetService("Players").LocalPlayer
player:LoadCharacter()            -- at a SpawnLocation, if there is one
player.Character.Humanoid.WalkSpeed = 24
```

Khione has one player. `LoadCharacter` makes an R6 rig (or a copy of
`StarterPlayer.StarterCharacter`), and from then on WASD or the arrow keys
walk it relative to the camera, Space jumps, and the camera follows:
right-drag turns it, the wheel zooms, and it pulls in front of walls. Set
`player.DevComputerMovementMode = "Scriptable"` to drive it yourself, or the
camera's `CameraType` to `"Scriptable"` to place the camera yourself.

The `Humanoid` hovers its root `HipHeight` above the floor, walks up steps,
is stopped by walls, falls off ledges and rides moving platforms. It has
Roblox's `Health`, `MaxHealth`, `WalkSpeed`, `JumpPower` / `JumpHeight`,
`MoveDirection`, `AutoRotate`, `PlatformStand`, `Sit` and `FloorMaterial`;
`Move`, `MoveTo` (with `MoveToFinished`), `TakeDamage` (a `ForceField`
blocks it), `ChangeState`, `GetState` and `SetStateEnabled`; and the
`Running`, `Jumping`, `FreeFalling`, `StateChanged`, `HealthChanged` and
`Died` events. At zero health its joints break and, after
`Players.RespawnTime`, a new character loads. Limbs swing as it walks; there
is no animation playback.

## Lighting and shadows

`Lighting.ClockTime` (or `TimeOfDay`) places the sun and the moon;
`GeographicLatitude` tilts their path. Surfaces are lit by the sun, by
`Ambient` and `OutdoorAmbient` (from above, as sky light), and by up to
32 `PointLight`, `SpotLight` and `SurfaceLight`s, with specular from the
material. `Brightness`, `ExposureCompensation`, `FogColor`, `FogStart` and
`FogEnd` apply; a `Sky` gives a sky with a sun disc, moon and stars, an
`Atmosphere` haze, `Clouds` cloud cover, and `ColorCorrectionEffect` grades
the frame.

Shadows from the sun are exact and soft-edged: with no render-to-texture in
`@nyk/gpu`, the fragment shader traces a ray to the sun against every
nearby shadow caster (up to 256 nearest the camera), so there is no shadow
map resolution, acne or peter-panning. `Lighting.GlobalShadows`,
`ShadowSoftness`, and each part's `CastShadow` control it; up to four
lights with `Shadows = true` cast them too.

Materials change more than colour: Neon glows, Glass and Ice shine, Metal
reflects the sky, and Grass, Wood, Brick, Concrete, Slate and the rest get
a procedural surface pattern. Parts outside the view are culled before
anything is uploaded.

## The interface

Everything under `game.PlayerGui` is drawn over the world;
`player.PlayerGui` and `game:GetService("PlayerGui")` find it too. A loaded
place's `StarterGui` is copied into it.

| class | |
| --- | --- |
| `ScreenGui` | A layer covering the window. `Enabled`, `DisplayOrder` (higher on top), `IgnoreGuiInset`. |
| `Frame` | A box. |
| `TextLabel`, `TextButton` | A box with text. |
| `TextBox` | Text that can be typed into: caret, selection, word jumps, clipboard, IME. `PlaceholderText`, `ClearTextOnFocus`, `MultiLine`, `TextEditable`, `CursorPosition`, `SelectionStart`; `Focused`, `FocusLost(enterPressed)`, `CaptureFocus`, `ReleaseFocus`. |
| `ImageLabel`, `ImageButton` | A box with an image. |
| `ScrollingFrame` | A box whose content scrolls with the wheel. `CanvasSize`, `CanvasPosition`, `AutomaticCanvasSize`, `ScrollingDirection`, `ScrollBarThickness`, `ScrollingSpeed`. |
| `CanvasGroup` | A box whose `GroupTransparency` fades everything in it. |
| `BillboardGui` | In the Workspace: interface over a part (`Adornee`), facing the camera. `StudsOffset`, `AlwaysOnTop`, `MaxDistance`; a Scale size is in studs. |
| `UICorner` | Rounds its parent. `CornerRadius` is a `UDim` of the shorter side. |
| `UIStroke` | Outlines its parent's text (`ApplyStrokeMode = "Contextual"`) or box (`"Border"`). `Color`, `Thickness`, `Transparency`. |
| `UIPadding` | Insets its parent's content. |
| `UIGradient` | Colours (`Color`, a `ColorSequence`) or fades (`Transparency`, a `NumberSequence`) its parent along `Rotation`, shifted by `Offset`. |
| `UIScale` | Scales its parent and everything in it. |
| `UIListLayout` | Stacks its siblings in a column or a row. `FillDirection`, `Padding`, `SortOrder`, `HorizontalAlignment`, `VerticalAlignment`, `AbsoluteContentSize`. |
| `UIGridLayout` | Arranges its siblings in cells. `CellSize`, `CellPadding`, `FillDirection`, `FillDirectionMaxCells`, `StartCorner`, alignment. |
| `UISizeConstraint`, `UIAspectRatioConstraint`, `UITextSizeConstraint` | Bound a box's size, its shape, or its `TextScaled` size. |

Every GuiObject has `Position` and `Size` (`UDim2`), `AnchorPoint`,
`AutomaticSize`, `Rotation` (degrees, clockwise, carried down to
descendants), `BackgroundColor3`, `BackgroundTransparency`,
`BorderSizePixel`, `BorderColor3`, `Visible`, `ZIndex`, `ClipsDescendants`,
`Active`, `LayoutOrder`, plus the read-only `AbsolutePosition`,
`AbsoluteSize` and `AbsoluteRotation` of the last frame drawn. Folders are
looked through.

Text objects have `Text`, `ContentText`, `RichText` (markup is stripped),
`TextColor3`, `TextSize`, `TextScaled`, `TextTransparency`, `TextXAlignment`,
`TextYAlignment`, `TextWrapped`, `TextTruncate`, `TextStrokeColor3`,
`TextStrokeTransparency`, `LineHeight`, `TextBounds` and `Font` (a
`ui.loadFont` / `ui.systemFont` font, or nil for Noto Sans).

Image objects have `Image` (a file path, or an `Image` or `Canvas` already
in memory), `ImageColor3`, `ImageTransparency`, `ScaleType` (`Stretch`,
`Fit`, `Crop`), `ImageRectOffset` and `ImageRectSize` for sprite sheets,
and `ResampleMode`. `rbxasset://` and web images, which only Roblox can
fetch, are left blank.

### The mouse

Every GuiObject fires `MouseEnter` and `MouseLeave`. Buttons also fire
`MouseButton1Down`, `MouseButton1Up`, `MouseButton1Click`, the same for
button 2, and `Activated(input, clickCount)` -- the one to use, which fires
once per click and not when the press is dragged off the button. Buttons
darken while hovered and pressed unless `AutoButtonColor = false`.

An `Active` object (buttons are, frames are not by default) takes the
click, and UserInputService reports it with `gameProcessedEvent` true, as
Roblox does, and the same goes for keys typed into a focused TextBox and
the wheel over a ScrollingFrame. Check it so world controls ignore them:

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

## Roblox places and models

```lua
game:LoadPlace("level.rbxl")                    -- into this game
local parts = game:GetObjects("car.rbxm")       -- unparented, as in Roblox
local parts, report = khione.Rbx.loadModel("car.rbxmx", game.Workspace)
print(khione.Rbx.describe(report))              -- what did not come across

khione.Rbx.saveModel({ model }, "car.rbxmx")    -- Studio opens these
khione.Rbx.savePlace(game, "level.rbxlx")
```

Both of Roblox's formats are read: binary (`.rbxl`, `.rbxm`, LZ4 or zstd
compressed — both decompressors are written in Neyuki) and XML (`.rbxlx`,
`.rbxmx`). Every class Khione has comes across as itself with its
properties, references (welds, `PrimaryPart`, `ObjectValue`), attributes and
tags; a class it lacks becomes a Folder of the same name with a
`RobloxClass` attribute, so nothing under it is lost. A place's Workspace,
Lighting, camera and StarterGui become the game's own; `--play` in
`tools/view.nyk` spawns a character at its SpawnLocation.

Scripts keep their `Source` but do not run: Khione's scripts are Neyuki
modules, and there is no Luau. Saving writes XML, which Studio and Khione
both open.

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

One mesh per shape is uploaded once. Every Part is its shape's mesh with a
different matrix, and the per-part data lives in a uniform **array** indexed
by `@builtin(instance_index)` — so the whole Workspace is one instanced draw
per shape per 512 parts, plus the transparent pass.

It has to work that way. `buffer:write` is `queue.write_buffer`, and queue
writes are ordered *before* the command buffer the draws are recorded into,
so the obvious design — write one matrix, draw, repeat — makes every part
render with the *last* part's transform. No error, just one box where there
should be fifty. Hence one buffer per batch, never two writes to one buffer
in a frame.

Per-part data is 112 bytes: a `mat4x4` model matrix, a colour, three
reciprocals and the material's parameters. The normal matrix is not sent — it is the inverse transpose of
the model matrix, and since `model3x3 = R * S`, its column *j* is just the
model's column *j* over `scale_j` squared. The shader reconstructs it.

## Known limits

- **Scripts in imported places do not run.** There is no Luau; write the
  behaviour in Neyuki against the imported tree.
- **Meshes and unions are drawn as their box.** `MeshPart` and
  `UnionOperation` keep their `MeshId` and bounds, but the mesh assets live
  on Roblox's servers. Terrain is not drawn.
- **No sound, particles, decals or textures on screen.** `Sound`,
  `ParticleEmitter`, `Decal` and `Texture` are kept as data.
- **No animation playback.** A walking character swings its limbs
  procedurally; an `Animator` or `Animation` is kept but plays nothing.
- **Some constraints are kept but not simulated**: `PrismaticConstraint`,
  `CylindricalConstraint`, `NoCollisionConstraint` (use collision groups).
- **Post effects other than colour correction are recorded, not drawn**,
  and `SurfaceGui` and `ViewportFrame` are not rendered: all need render
  targets `@nyk/gpu` does not have yet. For the same reason `CanvasGroup`
  fades each item rather than the group as one image.
- **Transparent parts write depth**, because `@nyk/gpu` ties the depth
  test and the depth write together. Sorting back to front covers most of
  it; intersecting transparent surfaces will be wrong.
- **Shadows cost per pixel per caster**, so only the 256 nearest casters
  to the camera cast them.
- **One player.** `Players` holds the LocalPlayer and nothing replicates.
- **The GUI needs the built-in renderer.** It shares its frame, so with
  `renderer = false` there is no GUI either.
- **Screenshots come out base64-encoded.** Neyuki's `fs.write` takes a
  string, and a Neyuki string is text, not bytes. Until `fs.write` accepts
  a `buffer`, a real `.png` needs `certutil -decode` or `base64 -d`.

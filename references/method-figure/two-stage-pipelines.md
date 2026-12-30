# Experience 3. Branches, intermediate objects and learned updates

Use this example for a method overview when the reader needs to follow an
input through parallel transformations, see what the next module receives,
or distinguish prescribed operations from trained components. It also suits
point clouds, tensor decompositions and probability paths. Choose it when
those visual roles fit the method. Other diagrams may need a different style.

## Point-cloud example

In panel (a), draw the source cloud entering a distribution predictor.
Show the candidate sets between panels. In panel (b), show how the mass
allocation stage updates those sets to produce the output cloud. Trace any
bypass separately along the lower edge. Repeat the cloud at each transition
so readers can follow the transformation with the caption covered.

| Design choice | Purpose to carry over |
| --- | --- |
| Bold serif (a)/(b) headings above lightly tinted groups | Give each stage a short verb or name. Keep the boundaries thin and the corners slightly rounded. |
| Aligned white insets with drawings of actual objects | Place comparable objects on the same baseline. Show the change inside the object. |
| Explicit intermediate samples between stages | Show what moves across the boundary. In a flow diagram mark actual paths, sample locations and shared slices. |
| Cool blue operations and warm peach networks | Mark which operations have learned parameters. Use a compact key when color carries meaning. |
| Thin arrows, split and merge points, secondary blue route | Trace every connection to an input or output. Show a bypass only if the method really carries that information. |
| Dashed enclosure and a repetition count | Compress repeated architecture only when it is actually repeated. |

## Working palette and checks

Suggested colors include pale cyan `#F8FFFF` and grey-green `#F4F6F2` for the
stage backgrounds, `#B5C7E7` for fixed operations, `#FBE5D6` and `#F4B183`
for learned blocks, and `#8DB4E2` for the auxiliary route. Reserve a stronger
accent for the changing evidence. A pre-existing paper palette can govern
data marks. Keep color meanings consistent within the figure.

At manuscript width, check that the input, the change at the central
operation and the final output can be identified without reading the caption.
Verify the legend against the training code. Distinguish a fixed computation,
a pretrained model held frozen and a trainable model whenever those differ.
Do not transfer object names, numeric values or recurrence from this reference.

"""Export project outlines to Birdfont's cubic path syntax."""
from fontTools.pens.basePen import BasePen


class CubicPen(BasePen):
    def __init__(self, output):
        super().__init__(None)
        self.output = output

    def _moveTo(self, point): self.output.moveTo(point)
    def _lineTo(self, point): self.output.lineTo(point)
    def _curveToOne(self, a, b, c): self.output.curveTo(a, b, c)
    def _qCurveToOne(self, a, b):
        start = self._getCurrentPoint()
        self.output.curveTo(tuple(start[k]+2*(a[k]-start[k])/3 for k in (0, 1)),
                            tuple(b[k]+2*(a[k]-b[k])/3 for k in (0, 1)), b)
    def _closePath(self): self.output.closePath()
    def _endPath(self): self.output.endPath()


def birdfont_paths(recording):
    def point(value):
        return ','.join(f'{coordinate/10:.5f}'.rstrip('0').rstrip('.') or '0'
                        for coordinate in value)
    paths, tokens, start, current = [], [], None, None
    for command, points in recording:
        if command == 'moveTo':
            if tokens: raise ValueError('Open source contour')
            start = current = points[0]
            tokens = ['B', point(start)]
        elif command == 'lineTo':
            current = points[0]
            tokens.extend(('M', point(current)))
        elif command == 'curveTo':
            if len(points) != 3: raise ValueError('Expected cubic source outlines')
            tokens.extend(('C', *(point(p) for p in points)))
            current = points[-1]
        elif command == 'closePath':
            if current != start: tokens.extend(('M', point(start)))
            paths.append(' '.join(tokens))
            tokens = []
        else:
            raise ValueError(f'Unsupported source command: {command}')
    if tokens: raise ValueError('Unclosed source contour')
    return paths

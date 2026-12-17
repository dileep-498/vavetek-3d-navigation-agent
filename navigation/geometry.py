
import math


def euclidean_distance(point1, point2):
    """
    Calculate Euclidean distance between two 3D points.
    """

    return math.sqrt(
        sum(
            (point2[i] - point1[i]) ** 2
            for i in range(3)
        )
    )


def point_to_box_distance(point, box):
    """
    Calculate minimum Euclidean distance from a point
    to an axis-aligned 3D bounding box.
    """

    minimum = box["min"]
    maximum = box["max"]

    squared_distance = 0.0

    for i in range(3):

        if point[i] < minimum[i]:
            difference = minimum[i] - point[i]

        elif point[i] > maximum[i]:
            difference = point[i] - maximum[i]

        else:
            difference = 0.0

        squared_distance += difference ** 2

    return math.sqrt(squared_distance)


def segment_length(point1, point2):
    """
    Calculate the length of a straight 3D segment.
    """

    return euclidean_distance(point1, point2)


def interpolate_segment(point1, point2, spacing=0.02):
    """
    Generate equally spaced points along a 3D segment.
    Includes both endpoints.
    """

    if spacing <= 0:
        raise ValueError("Spacing must be positive")

    distance = segment_length(point1, point2)

    number_of_segments = max(
        1,
        math.ceil(distance / spacing)
    )

    points = []

    for i in range(number_of_segments + 1):

        t = i / number_of_segments

        point = [
            point1[j] + t * (point2[j] - point1[j])
            for j in range(3)
        ]

        points.append(point)

    return points


def segment_to_box_distance(point1, point2, box):
    """
    Calculate the exact minimum Euclidean distance
    between a 3D line segment and an axis-aligned box.

    Uses piecewise quadratic minimization.
    """

    minimum = box["min"]
    maximum = box["max"]

    direction = [
        point2[i] - point1[i]
        for i in range(3)
    ]

    # Find parameter values where the segment crosses
    # the six planes defining the box.
    breakpoints = [0.0, 1.0]

    for i in range(3):

        if direction[i] != 0:

            for boundary in (minimum[i], maximum[i]):

                t = (boundary - point1[i]) / direction[i]

                if 0.0 < t < 1.0:
                    breakpoints.append(t)

    breakpoints = sorted(set(breakpoints))

    best_squared_distance = float("inf")

    # Each interval has a fixed relationship to the box:
    # below, inside, or above for every coordinate.
    for left, right in zip(
        breakpoints[:-1],
        breakpoints[1:]
    ):

        midpoint = (left + right) / 2

        constant_terms = []
        direction_terms = []

        for i in range(3):

            coordinate = (
                point1[i] + midpoint * direction[i]
            )

            if coordinate < minimum[i]:

                constant_terms.append(
                    point1[i] - minimum[i]
                )

                direction_terms.append(direction[i])

            elif coordinate > maximum[i]:

                constant_terms.append(
                    point1[i] - maximum[i]
                )

                direction_terms.append(direction[i])

            else:

                constant_terms.append(0.0)
                direction_terms.append(0.0)

        denominator = sum(
            value ** 2 for value in direction_terms
        )

        if denominator == 0:

            candidates = [left, right]

        else:

            numerator = sum(
                constant_terms[i] * direction_terms[i]
                for i in range(3)
            )

            optimal_t = -numerator / denominator

            optimal_t = max(
                left,
                min(right, optimal_t)
            )

            candidates = [left, right, optimal_t]

        for t in candidates:

            squared_distance = 0.0

            for i in range(3):

                coordinate = (
                    point1[i] + t * direction[i]
                )

                if coordinate < minimum[i]:
                    difference = minimum[i] - coordinate

                elif coordinate > maximum[i]:
                    difference = coordinate - maximum[i]

                else:
                    difference = 0.0

                squared_distance += difference ** 2

            best_squared_distance = min(
                best_squared_distance,
                squared_distance
            )

    return math.sqrt(best_squared_distance)


def polyline_length(waypoints):
    """
    Calculate total length of a route containing
    multiple consecutive straight segments.
    """

    return sum(
        segment_length(waypoints[i], waypoints[i + 1])
        for i in range(len(waypoints) - 1)
    )

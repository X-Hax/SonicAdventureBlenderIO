from mathutils import Matrix


def get_normal_matrix(matrix: Matrix):
    return matrix.to_3x3().transposed().inverted()
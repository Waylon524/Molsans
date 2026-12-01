"""Latin letters with joined bowls and the two German sharp S forms."""


def add_western_letters(g):
    # The vertical shared with E leaves a broad triangular counter in Æ.
    g('Æ', 844,
      (82, 'M63 9 L329 650 Q342 680 366 680 H434'),
      'M786 680 H426 V40 H793',
      (69, 'M152 228 H427'), (74, 'M426 367 H742'))
    g('Œ', 898,
      'M481 680 H344 C178 680 87 547 87 361 C87 177 179 40 344 40 H481 Z',
      'M480 680 H839 M480 40 H846', (74, 'M480 367 H792'))

    # An open upper terminal and low left bowl distinguish æ from round œ.
    # Both finish with the inclined bar and open aperture of Molsans e.
    g('æ', 857,
      'M73 431 C123 474 175 493 244 493 C350 493 415 432 415 334 '
      'V236 C415 109 342 31 235 31 C139 31 77 78 77 159 '
      'C77 246 142 300 255 300 H416',
      'M417 226 L770 307 C772 421 703 493 599 493 '
      'C487 493 415 395 415 259 C415 125 490 32 605 32 '
      'C675 32 732 54 786 94')
    g('œ', 878,
      'M444 265 C444 400 370 494 264 494 C155 494 82 396 82 265 '
      'C82 130 152 31 266 31 C376 31 444 130 444 265 Z',
      'M445 226 L796 307 C798 420 729 493 625 493 '
      'C514 493 444 395 444 259 C444 126 515 32 631 32 '
      'C701 32 758 54 811 94')

    # The rounded lowercase shoulder curls into the spine.
    g('ß', 590,
      'M102 0 V510 C102 637 151 712 261 712 C358 712 420 651 420 570 '
      'C420 493 385 458 341 428 C306 404 288 384 288 356 '
      'C288 324 311 307 352 291 C444 255 505 232 505 166 '
      'C505 83 439 32 351 32 C313 32 286 40 257 56')
    # A short horizontal crown flows through a broad shoulder into the
    # diagonal. Both sides of the shoulder share a vertical tangent.
    g('ẞ', 677,
      'M107 0 V508 C107 622 171 679 273 679 H310 '
      'C418 679 495 647 495 580 C495 547 476 526 453 504 '
      'L373 428 C348 404 328 383 328 352 C328 324 352 305 394 292 '
      'C491 262 588 250 588 165 C588 84 509 33 409 33 '
      'C355 33 300 48 253 76')

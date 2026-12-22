// SPDX-License-Identifier: MIT
.global _start
.text
_start:
    mov x8, #162
    svc #0
    ldr x0, =0xfee1dead
    ldr x1, =672274793
    ldr x2, =0xa1b2c3d4
    adr x3, mode
    mov x8, #142
    svc #0
    mov x0, #1
    mov x8, #93
    svc #0
mode:
    .asciz "bootloader"

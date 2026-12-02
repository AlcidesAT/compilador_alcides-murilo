.data
quantidade: .word 0
anterior: .word 0
atual: .word 0
i: .word 0
temp1: .word 0
proximo: .word 0
temp2: .word 0
j: .word 0
temp3: .word 0
temp4: .word 0
texto1: .asciz "Fibonacci com loop:"
texto2: .asciz "Fibonacci recursivo:"

.text
.globl main

main:
    li   t0, 10
    la   t1, quantidade
    sw   t0, 0(t1)
    li   a7, 4
    la   a0, texto1
    ecall
    li   a7, 11
    li   a0, 10
    ecall
    li   t0, 0
    la   t1, anterior
    sw   t0, 0(t1)
    li   t0, 1
    la   t1, atual
    sw   t0, 0(t1)
    li   t0, 0
    la   t1, i
    sw   t0, 0(t1)
L1:
    lw   t0, i
    lw   t1, quantidade
    bge  t0, t1, L2
    li   a7, 1
    lw   a0, anterior
    ecall
    li   a7, 11
    li   a0, 10
    ecall
    lw   t0, anterior
    lw   t1, atual
    add  t0, t0, t1
    la   t1, temp1
    sw   t0, 0(t1)
    lw   t0, temp1
    la   t1, proximo
    sw   t0, 0(t1)
    lw   t0, atual
    la   t1, anterior
    sw   t0, 0(t1)
    lw   t0, proximo
    la   t1, atual
    sw   t0, 0(t1)
    lw   t0, i
    li   t1, 1
    add  t0, t0, t1
    la   t1, temp2
    sw   t0, 0(t1)
    lw   t0, temp2
    la   t1, i
    sw   t0, 0(t1)
    j    L1
L2:
    li   a7, 4
    la   a0, texto2
    ecall
    li   a7, 11
    li   a0, 10
    ecall
    li   t0, 0
    la   t1, j
    sw   t0, 0(t1)
L3:
    lw   t0, j
    lw   t1, quantidade
    bge  t0, t1, L4
    lw   a0, j
    jal  fib
    mv   t0, a0
    la   t1, temp3
    sw   t0, 0(t1)
    li   a7, 1
    lw   a0, temp3
    ecall
    li   a7, 11
    li   a0, 10
    ecall
    lw   t0, j
    li   t1, 1
    add  t0, t0, t1
    la   t1, temp4
    sw   t0, 0(t1)
    lw   t0, temp4
    la   t1, j
    sw   t0, 0(t1)
    j    L3
L4:
    li   a7, 10
    ecall

fib:
    addi sp, sp, -400
    sw   ra, 0(sp)
    sw   a0, 4(sp)
    lw   t0, 4(sp)
    li   t1, 2
    bge  t0, t1, L5
    lw   a0, 4(sp)
    lw   ra, 0(sp)
    addi sp, sp, 400
    ret
L5:
    lw   t0, 4(sp)
    li   t1, 1
    sub  t0, t0, t1
    sw   t0, 8(sp)
    lw   a0, 8(sp)
    jal  fib
    mv   t0, a0
    sw   t0, 12(sp)
    lw   t0, 4(sp)
    li   t1, 2
    sub  t0, t0, t1
    sw   t0, 16(sp)
    lw   a0, 16(sp)
    jal  fib
    mv   t0, a0
    sw   t0, 20(sp)
    lw   t0, 12(sp)
    lw   t1, 20(sp)
    add  t0, t0, t1
    sw   t0, 24(sp)
    lw   a0, 24(sp)
    lw   ra, 0(sp)
    addi sp, sp, 400
    ret

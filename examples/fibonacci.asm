.data
texto1: .asciz "Fibonacci com loop:"
texto2: .asciz "Fibonacci recursivo:"

.text

main:
    addi sp, sp, -400
    sw   ra, 0(sp)
    li   t0, 10
    sw   t0, 4(sp)
    la   a0, texto1
    li   a7, 4
    ecall
    li   a0, 10
    li   a7, 11
    ecall
    li   t0, 0
    sw   t0, 8(sp)
    li   t0, 1
    sw   t0, 12(sp)
    li   t0, 0
    sw   t0, 16(sp)
L1:
    lw   t0, 16(sp)
    lw   t1, 4(sp)
    slt  t0, t0, t1
    sw   t0, 20(sp)
    lw   t0, 20(sp)
    beqz t0, L2
    lw   a0, 8(sp)
    li   a7, 1
    ecall
    li   a0, 10
    li   a7, 11
    ecall
    lw   t0, 8(sp)
    lw   t1, 12(sp)
    add  t0, t0, t1
    sw   t0, 24(sp)
    lw   t0, 24(sp)
    sw   t0, 28(sp)
    lw   t0, 12(sp)
    sw   t0, 8(sp)
    lw   t0, 28(sp)
    sw   t0, 12(sp)
    lw   t0, 16(sp)
    li   t1, 1
    add  t0, t0, t1
    sw   t0, 32(sp)
    lw   t0, 32(sp)
    sw   t0, 16(sp)
    j    L1
L2:
    la   a0, texto2
    li   a7, 4
    ecall
    li   a0, 10
    li   a7, 11
    ecall
    li   t0, 0
    sw   t0, 36(sp)
L3:
    lw   t0, 36(sp)
    lw   t1, 4(sp)
    slt  t0, t0, t1
    sw   t0, 40(sp)
    lw   t0, 40(sp)
    beqz t0, L4
    lw   a0, 36(sp)
    jal  fib
    sw   a0, 44(sp)
    lw   a0, 44(sp)
    li   a7, 1
    ecall
    li   a0, 10
    li   a7, 11
    ecall
    lw   t0, 36(sp)
    li   t1, 1
    add  t0, t0, t1
    sw   t0, 48(sp)
    lw   t0, 48(sp)
    sw   t0, 36(sp)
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
    slt  t0, t0, t1
    sw   t0, 8(sp)
    lw   t0, 8(sp)
    beqz t0, L5
    lw   a0, 4(sp)
    lw   ra, 0(sp)
    addi sp, sp, 400
    ret
L5:
    lw   t0, 4(sp)
    li   t1, 1
    sub  t0, t0, t1
    sw   t0, 12(sp)
    lw   a0, 12(sp)
    jal  fib
    sw   a0, 16(sp)
    lw   t0, 4(sp)
    li   t1, 2
    sub  t0, t0, t1
    sw   t0, 20(sp)
    lw   a0, 20(sp)
    jal  fib
    sw   a0, 24(sp)
    lw   t0, 16(sp)
    lw   t1, 24(sp)
    add  t0, t0, t1
    sw   t0, 28(sp)
    lw   a0, 28(sp)
    lw   ra, 0(sp)
    addi sp, sp, 400
    ret

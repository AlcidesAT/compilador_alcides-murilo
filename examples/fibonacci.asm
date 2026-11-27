.data
v_quantidade: .word 0
str_1: .asciz "Fibonacci com loop:"
v_anterior: .word 0
v_atual: .word 0
v_i: .word 0
v_t1: .word 0
v_t2: .word 0
v_proximo: .word 0
v_t3: .word 0
str_9: .asciz "Fibonacci recursivo:"
v_j: .word 0
v_t4: .word 0
v_t5: .word 0
v_t6: .word 0

.text
main:
    li   t0, 10
    sw   t0, v_quantidade, t2
    la   a0, str_1
    li   a7, 4
    ecall
    li   a0, 10
    li   a7, 11
    ecall
    li   t0, 0
    sw   t0, v_anterior, t2
    li   t0, 1
    sw   t0, v_atual, t2
    li   t0, 0
    sw   t0, v_i, t2
L1:
    lw   t0, v_i
    lw   t1, v_quantidade
    slt  t0, t0, t1
    sw   t0, v_t1, t2
    lw   t0, v_t1
    beqz t0, L2
    lw   a0, v_anterior
    li   a7, 1
    ecall
    li   a0, 10
    li   a7, 11
    ecall
    lw   t0, v_anterior
    lw   t1, v_atual
    add  t0, t0, t1
    sw   t0, v_t2, t2
    lw   t0, v_t2
    sw   t0, v_proximo, t2
    lw   t0, v_atual
    sw   t0, v_anterior, t2
    lw   t0, v_proximo
    sw   t0, v_atual, t2
    lw   t0, v_i
    li   t1, 1
    add  t0, t0, t1
    sw   t0, v_t3, t2
    lw   t0, v_t3
    sw   t0, v_i, t2
    j    L1
L2:
    la   a0, str_9
    li   a7, 4
    ecall
    li   a0, 10
    li   a7, 11
    ecall
    li   t0, 0
    sw   t0, v_j, t2
L3:
    lw   t0, v_j
    lw   t1, v_quantidade
    slt  t0, t0, t1
    sw   t0, v_t4, t2
    lw   t0, v_t4
    beqz t0, L4
    lw   a0, v_j
    jal  f_fib
    sw   a0, v_t5, t2
    lw   a0, v_t5
    li   a7, 1
    ecall
    li   a0, 10
    li   a7, 11
    ecall
    lw   t0, v_j
    li   t1, 1
    add  t0, t0, t1
    sw   t0, v_t6, t2
    lw   t0, v_t6
    sw   t0, v_j, t2
    j    L3
L4:
    li   a7, 10
    ecall

f_fib:
    addi sp, sp, -32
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
    addi sp, sp, 32
    ret
L5:
    lw   t0, 4(sp)
    li   t1, 1
    sub  t0, t0, t1
    sw   t0, 12(sp)
    lw   a0, 12(sp)
    jal  f_fib
    sw   a0, 16(sp)
    lw   t0, 4(sp)
    li   t1, 2
    sub  t0, t0, t1
    sw   t0, 20(sp)
    lw   a0, 20(sp)
    jal  f_fib
    sw   a0, 24(sp)
    lw   t0, 16(sp)
    lw   t1, 24(sp)
    add  t0, t0, t1
    sw   t0, 28(sp)
    lw   a0, 28(sp)
    lw   ra, 0(sp)
    addi sp, sp, 32
    ret

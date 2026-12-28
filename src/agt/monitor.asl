// Agente auxiliar de control del experimento (no forma parte del modelo):
// informa del avance y detiene el sistema cuando Interseccion publica fin.
+ronda(T) : T mod 500 == 0 <- .print("ronda ", T).
+fin(_) <- .wait(300); .stopMAS.
{ include("$jacamo/templates/common-cartago.asl") }

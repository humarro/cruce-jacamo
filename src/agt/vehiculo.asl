// Agente vehiculo: decide en cada ronda si cede o cruza (apartados 2.3 y 4.2; Figura B.8).
// Creencias iniciales que da el .jcm: perfil(P), semilla(S) y las preferencias del vehículo, que ningún artefacto le dicta:
// w(W), coste de espera base; c(C), coste de una colisión; f(F), sanción esperada por cruzar sin prioridad.

// ---------------------------------------------------------------- parámetros (apartados 2.2.9, 2.3.2 y 2.3.8)
umbral_rep(0.5).          // theta_rep
l(0).                     // L, coste legal de chocar sin prioridad; el plan experimental no le da valor
k_rol(2). m_rol(3). ventana_rol(10).
espera_msg(500).          // tiempo máximo de espera de los mensajes V2V (ms)
encuentros([]).           // resultados de los últimos M encuentros (ok / malo)
cesiones(0).              // cesiones seguidas ante incumplidores

// ---------------------------------------------------------------- geometría y percepción
eje(norte, ns). eje(sur, ns). eje(este, eo). eje(oeste, eo).
perpendiculares(A, B) :- eje(A, E1) & eje(B, E2) & E1 \== E2.
derecha(sur, este). derecha(este, norte). derecha(norte, oeste). derecha(oeste, sur).

soy_cabeza(R) :- .my_name(Me) & cola(R, [Me|_]).
presente(R) :- cabeza(R, O) & O >= 0.
activa(R, T) :- cabeza(R, O) & O >= 0 & O < T.            // ya ha pasado su ronda de reacción
rival(R, R2, T) :- perpendiculares(R, R2) & activa(R2, T).
hay_rival(R, T) :- rival(R, _, T).

// coste de espera actual w_i(tau) (impaciencia, apartado 2.2.2)
w_actual(Tau, WT) :- w(W) & config(_, _, true) & WT = W * (1 + Tau).
w_actual(_, W)    :- w(W) & not config(_, _, true).

// ---------------------------------------------------------------- matriz de utilidad (Tablas 2.1 y 2.2)
// utilidad(Rho, Tau, MiAccion, AccionDelRival, U): lo que vale para este vehículo cada resultado del encuentro.
// Interseccion solo aplica las consecuencias físicas: quién pasa, quién espera y quién choca.
utilidad(_, Tau, ceder, _, U)       :- w_actual(Tau, WT) & U = -WT.
utilidad(-1, _, cruzar, ceder, U)   :- f(F) & U = -F.
utilidad(-1, _, cruzar, cruzar, U)  :- c(C) & l(L) & f(F) & U = -(C + L + F).
utilidad(Rho, _, cruzar, ceder, 0)  :- Rho \== -1.
utilidad(Rho, _, cruzar, cruzar, U) :- Rho \== -1 & c(C) & U = -C.

// mejor respuesta a una acción del rival: cruzar conviene si vale al menos tanto como ceder
conviene_cruzar(Rho, Tau, AccRival) :-
   utilidad(Rho, Tau, cruzar, AccRival, Ux) & utilidad(Rho, Tau, ceder, AccRival, Uc) & Ux >= Uc.

// probabilidad de cruzar en el equilibrio del encuentro repetido (apartado 2.3.7): la que deja indiferente a un rival
// con esta misma matriz (la del rival es privada) cuando un bloqueo obliga a decidir otra vez. Es la raíz positiva de
//   (Uxx - Uxc) q^2 + (Uxc - Ucx + Ucc) q - Ucc = 0,   que con la Tabla 2.1 vale q* = sqrt(w_i(tau) / C)
prob_cruzar(Tau, Q) :-
   utilidad(0, Tau, cruzar, cruzar, Uxx) & utilidad(0, Tau, cruzar, ceder, Uxc) &
   utilidad(0, Tau, ceder, cruzar, Ucx) & utilidad(0, Tau, ceder, ceder, Ucc) &
   K2 = Uxx - Uxc & K1 = Uxc - Ucx + Ucc &
   Q = (-K1 - math.sqrt(K1 * K1 + 4 * K2 * Ucc)) / (2 * K2).

// posición de prioridad rho (apartado 2.2.9)
rho(_, 0)  :- presente(norte) & presente(este) & presente(sur) & presente(oeste).
rho(R, -1) :- derecha(R, D) & presente(D).
rho(_, 1).

mi_rol(Rol) :- rol_actual(Rol).
mi_rol(cumplidor).

// mensajes V2V recibidos en la ronda T
ids_recibidos(R, T)  :- not (rival(R, R2, T) & not cam(T, R2)[source(_)]).
pujas_recibidas(T)   :- not (activa(R2, T) & not puja(T, R2, _)[source(_)]).

// ---------------------------------------------------------------- inicio
!inicio.

+!inicio : perfil(P) & w(W) & c(C)
   <- .wait(focused(_, interseccion, _));
      .wait(focused(_, logger, _));
      .my_name(Me);
      .wait(play(Me, _, _), 5000, _);
      if (play(Me, R0, _)) { +rol_actual(R0) } else { +rol_actual(cumplidor) }
      ?mi_rol(Rol);
      registrarEvento(0, rol, Rol);
      unirse(W, C, P).                                      // declara sus costes para las métricas y el óptimo de referencia

// ---------------------------------------------------------------- ciclo de cada ronda
// si el evento se atiende tarde, el vehículo puede creerse ya cabeza de una ronda anterior: se ignora
+ronda(T) : soy_cabeza(R) & cabeza(R, O) & O <= T <- !turno(T, R).

+!turno(T, R) : cabeza(R, O)
   <- Tau = T - O;
      !limpiar(T);
      if (config(reputacion, _, _)) {
          !difundir(cam(T, R))                              // T3: identificador (también en la ronda de reacción)
      }
      if (Tau >= 1) {
          if (config(subasta, _, _) & hay_rival(R, T)) {
              ?w_actual(Tau, B);
              +puja(T, R, B)[source(self)];
              !difundir(puja(T, R, B))                      // T4: puja sellada
          }
          !decidir(T, R, Tau, A);                           // T6
          !anotar_encuentro(T, R);
          -+ultima(T, A);
          if (A == cruzar) { cruzar } else { ceder }        // T7
      }.
-!turno(T, R) <- .print("fallo en la ronda ", T).

+!limpiar(T)
   <- for (cam(T0, R0)[source(S)] & T0 < T) { -cam(T0, R0)[source(S)] }
      for (puja(T0, R0, B0)[source(S)] & T0 < T) { -puja(T0, R0, B0)[source(S)] }.

+!difundir(M)
   <- .broadcast(tell, M);
      .term2string(M, Str); .length(Str, N);
      registrarMensaje(N).

// solo las cabezas guardan los mensajes V2V; el resto los ignora
+!kqml_received(S, tell, cam(T, R), _)    : soy_cabeza(_) <- +cam(T, R)[source(S)].
+!kqml_received(_, tell, cam(_, _), _).
+!kqml_received(S, tell, puja(T, R, B), _) : soy_cabeza(_) <- +puja(T, R, B)[source(S)].
+!kqml_received(_, tell, puja(_, _, _), _).

// ---------------------------------------------------------------- decisión (Figura B.8)

// semáforo fijo u óptimo central: se obedece la fase
+!decidir(_, R, _, A) : config(M, _, _) & (M == semaforo | M == optimo)
   <- ?eje(R, E);
      if (fase(E)) { A = cruzar } else { A = ceder }.

// escenario con norma de prioridad a la derecha
+!decidir(T, R, Tau, A) : config(M, true, _)
   <- ?rho(R, Rho);
      ?mi_rol(Rol);
      if (Rol == cumplidor & Rho == -1) {
          ?derecha(R, D);
          // si quien viene por la derecha está en su ronda de reacción no puede cruzar, así que responde a "ceder":
          // por impaciencia, cruza y acepta la sanción en cuanto w_i(tau) >= F
          if (not activa(D, T) & conviene_cruzar(-1, Tau, ceder)) { A = cruzar }
          else { A = ceder }
      } elif (Rol == cumplidor & Rho == 1) {
          if (perfil(reactivo) & M == reputacion & hay_rival(R, T)) {
              !reputaciones(T, R, L);
              if (.member([_, _, Rj], L) & umbral_rep(Th) & Rj < Th) { !mixta(Tau, A) }
              else { A = cruzar }
          } else { A = cruzar }
      } else {
          !mecanismo(T, R, Tau, A)                          // rho = 0 o incumplidor
      }.

// escenario sin norma
+!decidir(T, R, Tau, A) <- !mecanismo(T, R, Tau, A).

+!mecanismo(T, R, _, cruzar) : not hay_rival(R, T).        // sin conflicto
+!mecanismo(T, R, _, A) : config(subasta, _, _) <- !subasta(T, R, A).
+!mecanismo(T, R, Tau, A) : perfil(P) <- !segun_perfil(P, T, R, Tau, A).

+!segun_perfil(agresivo, _, _, _, cruzar).
// cooperativo: cede a quien llegó antes y, si llegaron a la vez, a quien viene por su derecha
+!segun_perfil(cooperativo, T, R, Tau, A) : cabeza(R, Oi) & derecha(R, D)
   <- if (cabeza(norte, Oi) & cabeza(este, Oi) & cabeza(sur, Oi) & cabeza(oeste, Oi)) {
          !mixta(Tau, A)                                    // empate en ciclo: nadie tiene a quién ceder
      } elif (rival(R, R2, T) & cabeza(R2, O2) & (O2 < Oi | (O2 == Oi & R2 == D))) {
          A = ceder
      } else { A = cruzar }.
+!segun_perfil(aleatorio, _, _, _, A)
   <- ?semilla(S); cruce.ia.azar(S, X);
      if (X < 0.5) { A = cruzar } else { A = ceder }.
+!segun_perfil(egoista, _, _, Tau, A) <- !mixta(Tau, A).
+!segun_perfil(reactivo, T, R, Tau, A) : config(reputacion, _, _)
   <- !reputaciones(T, R, L);                              // convención de llegada (apartado 2.3.8)
      ?cabeza(R, Oi);
      ?umbral_rep(Th);
      if (.member([_, O2, Rj], L) & O2 < Oi & Rj >= Th) { A = ceder }
      elif (not (.member([_, O2, _], L) & O2 <= Oi)) { A = cruzar }
      else { !mixta(Tau, A) }.
+!segun_perfil(reactivo, _, _, Tau, A) <- !mixta(Tau, A).  // juego puro: sin identificadores

// estrategia mixta del equilibrio dinámico, calculada con la matriz de utilidad (apartado 2.3.7)
+!mixta(Tau, A) : semilla(S)
   <- ?prob_cruzar(Tau, Q);
      cruce.ia.azar(S, X);
      if (X < Q) { A = cruzar } else { A = ceder }.

// lista [Rama, OrdenLlegada, R_j] de los rivales activos, con su reputación consultada en Reputacion (V2I)
+!reputaciones(T, R, L)
   <- ?espera_msg(Ms);
      .wait(ids_recibidos(R, T), Ms, _);
      .findall([R2, O2, S], (rival(R, R2, T) & cabeza(R2, O2) & cam(T, R2)[source(S)]), L0);
      !consultar_todos(L0, L).
+!consultar_todos([], []).
+!consultar_todos([[R2, O2, S] | Resto], [[R2, O2, Rj] | L])
   <- consultar(S, Rj);
      !consultar_todos(Resto, L).

// subasta de segundo precio por eje, resuelta localmente por cada vehículo (apartado 2.3.8)
+!subasta(T, R, A)
   <- ?espera_msg(Ms);
      .wait(pujas_recibidas(T), Ms, _);
      .findall(p(B, R2), puja(T, R2, B)[source(_)], Pujas);
      .max(Pujas, p(BMax, RMax));
      ?eje(RMax, EG); ?eje(R, E);
      if (E == EG) {
          A = cruzar;
          if (RMax == R) {                                  // el ganador paga la puja más alta del otro eje
              .findall(B2, (puja(T, R3, B2)[source(_)] & eje(R3, E3) & E3 \== EG), Otras);
              if (Otras \== []) { .max(Otras, Pago); ?ronda(T); registrarEvento(T, pago, Pago) }
          }
      } else { A = ceder }.

// ---------------------------------------------------------------- resultado y cambio de rol (apartado 2.2.9)
@ae1[atomic] +!anotar_encuentro(T, R) : hay_rival(R, T) | (config(_, true, _) & rho(R, -1))
   <- ?encuentros(L); ?ventana_rol(M);
      .concat([ok(T)], L, L1);
      .length(L1, N);
      if (N > M) { .delete(M, L1, L2); -+encuentros(L2) } else { -+encuentros(L1) }.
+!anotar_encuentro(_, _).

// T es la ronda en la que ocurrió el suceso; la creencia ronda(_) puede haber cambiado ya al procesar la señal
+colision(A, B, T) : .my_name(Me) & (A == Me | B == Me)
   <- !malo(T); -+cesiones(0).
+sancion(Me, _, T) : .my_name(Me) <- !malo(T).
+cruce(Me) : .my_name(Me) <- -+cesiones(0).
@cs1[atomic] +sancion(Otro, R2, T) : .my_name(Me) & Otro \== Me & ultima(T, ceder) & soy_cabeza(R) & perpendiculares(R, R2)
   <- ?cesiones(N); -+cesiones(N + 1); !revisar_rol(T).

// una ronda cuenta como mucho una vez, aunque haya colisión y sanción a la vez
@ml1[atomic] +!malo(T) : encuentros([malo(T) | _]).
@ml2[atomic] +!malo(T)
   <- ?encuentros(L);
      if (L = [ok(T) | Resto]) { -+encuentros([malo(T) | Resto]) } else { -+encuentros([malo(T) | L]) }
      !revisar_rol(T).

@rr1[atomic] +!revisar_rol(T) : mi_rol(incumplidor) & encuentros(L) & k_rol(K) & .findall(x, .member(malo(_), L), Ms) & .length(Ms, NM) & NM >= K
   <- !cambiar_rol(T, incumplidor, cumplidor).
@rr2[atomic] +!revisar_rol(T) : mi_rol(cumplidor) & cesiones(N) & m_rol(M) & N >= M
   <- !cambiar_rol(T, cumplidor, incumplidor).
+!revisar_rol(_).

+!cambiar_rol(T, Viejo, Nuevo)
   <- -+rol_actual(Nuevo);
      leaveRole(Viejo);
      adoptRole(Nuevo);
      -+encuentros([]); -+cesiones(0);
      registrarEvento(T, rol, Nuevo).
-!cambiar_rol(T, _, _) <- .print("no se pudo cambiar de rol en la ronda ", T).

{ include("$jacamo/templates/common-cartago.asl") }
{ include("$jacamo/templates/common-moise.asl") }

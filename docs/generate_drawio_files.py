# -*- coding: utf-8 -*-
"""
Generador de archivos .drawio para Draw.io / Diagrams.net
Contiene los 3 niveles del DFD con notación formal Gane & Sarson
"""

import xml.sax.saxutils as saxutils

def escape(s):
    return saxutils.escape(s)

def build_drawio_file():
    # Model 1: Nivel 0
    p0_xml = """
      <root>
        <mxCell id="0" />
        <mxCell id="1" parent="0" />
        
        <!-- Proceso Central 0.0 -->
        <mxCell id="P0" value="&lt;b&gt;0.0 SISTEMA AI FITNESS COACH&lt;/b&gt;&lt;br&gt;&lt;hr&gt;&lt;font style=&quot;font-size: 11px;&quot;&gt;Prescripción Biomecánica, Nutrición Dinámica&lt;br&gt;y Telemetría de Entrenamiento&lt;/font&gt;" style="rounded=1;whiteSpace=wrap;html=1;arcSize=15;fillColor=#F0FDF4;strokeColor=#059669;strokeWidth=3;fontFamily=Segoe UI;fontSize=14;fontColor=#064E3B;spacing=8;" vertex="1" parent="1">
          <mxGeometry x="420" y="240" width="320" height="130" as="geometry" />
        </mxCell>

        <!-- Entidad 1: Atleta -->
        <mxCell id="E1" value="&lt;b&gt;👤 ATLETA / USUARIO&lt;/b&gt;&lt;br&gt;(Cliente Móvil / Web)" style="whiteSpace=wrap;html=1;fillColor=#F8FAFC;strokeColor=#0284C7;strokeWidth=2.5;fontFamily=Segoe UI;fontSize=13;fontColor=#0F172A;" vertex="1" parent="1">
          <mxGeometry x="60" y="160" width="200" height="90" as="geometry" />
        </mxCell>

        <!-- Entidad 2: Entrenador -->
        <mxCell id="E2" value="&lt;b&gt;🏋️ ENTRENADOR PRO&lt;/b&gt;&lt;br&gt;(Coach Certificado)" style="whiteSpace=wrap;html=1;fillColor=#F8FAFC;strokeColor=#0284C7;strokeWidth=2.5;fontFamily=Segoe UI;fontSize=13;fontColor=#0F172A;" vertex="1" parent="1">
          <mxGeometry x="900" y="160" width="200" height="90" as="geometry" />
        </mxCell>

        <!-- Entidad 3: Administrador -->
        <mxCell id="E3" value="&lt;b&gt;🛡️ ADMINISTRADOR&lt;/b&gt;&lt;br&gt;(Gestión del Sistema)" style="whiteSpace=wrap;html=1;fillColor=#F8FAFC;strokeColor=#0284C7;strokeWidth=2.5;fontFamily=Segoe UI;fontSize=13;fontColor=#0F172A;" vertex="1" parent="1">
          <mxGeometry x="60" y="380" width="200" height="90" as="geometry" />
        </mxCell>

        <!-- Entidad 4: Google Gemini API -->
        <mxCell id="E4" value="&lt;b&gt;🤖 GOOGLE GEMINI API&lt;/b&gt;&lt;br&gt;(Motor LLM 1.5 Pro)" style="whiteSpace=wrap;html=1;fillColor=#FFFBEB;strokeColor=#D97706;strokeWidth=2.5;fontFamily=Segoe UI;fontSize=13;fontColor=#78350F;" vertex="1" parent="1">
          <mxGeometry x="900" y="380" width="200" height="90" as="geometry" />
        </mxCell>

        <!-- Flechas E1 <-> P0 -->
        <mxCell id="F1" value="Credenciales, Ficha antropométrica,&lt;br&gt;alergias y reporte de dolor" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;exitX=1;exitY=0.3;exitDx=0;exitDy=0;entryX=0;entryY=0.3;entryDx=0;entryDy=0;strokeColor=#0284C7;strokeWidth=2;fontSize=11;fontFamily=Segoe UI;fontColor=#0369A1;" edge="1" parent="1" source="E1" target="P0">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="F2" value="Plan de entrenamiento adaptado,&lt;br&gt;menú sin alérgenos y guía GIF" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;exitX=0;exitY=0.7;exitDx=0;exitDy=0;entryX=1;entryY=0.7;entryDx=0;entryDy=0;strokeColor=#059669;strokeWidth=2;fontSize=11;fontFamily=Segoe UI;fontColor=#047857;" edge="1" parent="1" source="P0" target="E1">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>

        <!-- Flechas E2 <-> P0 -->
        <mxCell id="F3" value="Disponibilidad, agenda,&lt;br&gt;avisos y notas de bitácora" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;exitX=0;exitY=0.3;exitDx=0;exitDy=0;entryX=1;entryY=0.3;entryDx=0;entryDy=0;strokeColor=#0284C7;strokeWidth=2;fontSize=11;fontFamily=Segoe UI;fontColor=#0369A1;" edge="1" parent="1" source="E2" target="P0">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="F4" value="Alumnos asignados, métricas RPE&lt;br&gt;y alertas de lesiones" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;exitX=1;exitY=0.7;exitDx=0;exitDy=0;entryX=0;entryY=0.7;entryDx=0;entryDy=0;strokeColor=#059669;strokeWidth=2;fontSize=11;fontFamily=Segoe UI;fontColor=#047857;" edge="1" parent="1" source="P0" target="E2">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>

        <!-- Flechas E3 <-> P0 -->
        <mxCell id="F5" value="Parámetros globales y roles" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;exitX=1;exitY=0.3;exitDx=0;exitDy=0;entryX=0.1;entryY=1;entryDx=0;entryDy=0;strokeColor=#475569;strokeWidth=1.8;fontSize=11;fontFamily=Segoe UI;" edge="1" parent="1" source="E3" target="P0">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="F6" value="Logs de seguridad y métricas" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;exitX=0.1;exitY=1;exitDx=0;exitDy=0;entryX=1;entryY=0.7;entryDx=0;entryDy=0;strokeColor=#475569;strokeWidth=1.8;fontSize=11;fontFamily=Segoe UI;" edge="1" parent="1" source="P0" target="E3">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>

        <!-- Flechas E4 <-> P0 -->
        <mxCell id="F7" value="Contexto clínico y deportivo anonimizado" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;exitX=0.9;exitY=1;exitDx=0;exitDy=0;entryX=0;entryY=0.3;entryDx=0;entryDy=0;strokeColor=#D97706;strokeWidth=2;fontSize=11;fontFamily=Segoe UI;fontColor=#B45309;" edge="1" parent="1" source="P0" target="E4">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="F8" value="Respuesta JSON calibrada de rutina y menú" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;exitX=0;exitY=0.7;exitDx=0;exitDy=0;entryX=0.9;entryY=1;entryDx=0;entryDy=0;strokeColor=#059669;strokeWidth=2;fontSize=11;fontFamily=Segoe UI;fontColor=#047857;" edge="1" parent="1" source="E4" target="P0">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
      </root>
    """

    # Model 2: Nivel 1
    p1_xml = """
      <root>
        <mxCell id="0" />
        <mxCell id="1" parent="0" />
        
        <!-- Entidades -->
        <mxCell id="E1_1" value="&lt;b&gt;👤 ATLETA / USUARIO&lt;/b&gt;" style="whiteSpace=wrap;html=1;fillColor=#F8FAFC;strokeColor=#0284C7;strokeWidth=2.5;fontFamily=Segoe UI;fontSize=13;fontColor=#0F172A;" vertex="1" parent="1">
          <mxGeometry x="40" y="260" width="180" height="80" as="geometry" />
        </mxCell>
        <mxCell id="E2_1" value="&lt;b&gt;🏋️ ENTRENADOR PRO&lt;/b&gt;" style="whiteSpace=wrap;html=1;fillColor=#F8FAFC;strokeColor=#0284C7;strokeWidth=2.5;fontFamily=Segoe UI;fontSize=13;fontColor=#0F172A;" vertex="1" parent="1">
          <mxGeometry x="960" y="440" width="180" height="80" as="geometry" />
        </mxCell>
        <mxCell id="E4_1" value="&lt;b&gt;🤖 API GEMINI 1.5 PRO&lt;/b&gt;" style="whiteSpace=wrap;html=1;fillColor=#FFFBEB;strokeColor=#D97706;strokeWidth=2.5;fontFamily=Segoe UI;fontSize=13;fontColor=#78350F;" vertex="1" parent="1">
          <mxGeometry x="960" y="160" width="180" height="80" as="geometry" />
        </mxCell>

        <!-- Procesos 1.0 a 5.0 -->
        <mxCell id="PR1" value="&lt;b&gt;1.0&lt;/b&gt; Autenticación y&lt;br&gt;Perfil Clínico" style="rounded=1;whiteSpace=wrap;html=1;arcSize=18;fillColor=#F0FDF4;strokeColor=#059669;strokeWidth=2.2;fontFamily=Segoe UI;fontSize=12;fontColor=#064E3B;" vertex="1" parent="1">
          <mxGeometry x="320" y="40" width="180" height="70" as="geometry" />
        </mxCell>
        <mxCell id="PR2" value="&lt;b&gt;2.0&lt;/b&gt; Prescripción y&lt;br&gt;Adaptación Deportiva" style="rounded=1;whiteSpace=wrap;html=1;arcSize=18;fillColor=#F0FDF4;strokeColor=#059669;strokeWidth=2.5;fontFamily=Segoe UI;fontSize=12;fontColor=#064E3B;" vertex="1" parent="1">
          <mxGeometry x="320" y="170" width="180" height="70" as="geometry" />
        </mxCell>
        <mxCell id="PR3" value="&lt;b&gt;3.0&lt;/b&gt; Nutrición Dinámica&lt;br&gt;y Filtro Alérgenos" style="rounded=1;whiteSpace=wrap;html=1;arcSize=18;fillColor=#F0FDF4;strokeColor=#059669;strokeWidth=2.2;fontFamily=Segoe UI;fontSize=12;fontColor=#064E3B;" vertex="1" parent="1">
          <mxGeometry x="320" y="300" width="180" height="70" as="geometry" />
        </mxCell>
        <mxCell id="PR4" value="&lt;b&gt;4.0&lt;/b&gt; Telemetría Biomecánica&lt;br&gt;y Visión Computacional" style="rounded=1;whiteSpace=wrap;html=1;arcSize=18;fillColor=#F0FDF4;strokeColor=#059669;strokeWidth=2.2;fontFamily=Segoe UI;fontSize=12;fontColor=#064E3B;" vertex="1" parent="1">
          <mxGeometry x="320" y="430" width="180" height="70" as="geometry" />
        </mxCell>
        <mxCell id="PR5" value="&lt;b&gt;5.0&lt;/b&gt; Gestión Coaching Pro,&lt;br&gt;Agenda y Muro Avisos" style="rounded=1;whiteSpace=wrap;html=1;arcSize=18;fillColor=#F0FDF4;strokeColor=#059669;strokeWidth=2.2;fontFamily=Segoe UI;fontSize=12;fontColor=#064E3B;" vertex="1" parent="1">
          <mxGeometry x="640" y="440" width="190" height="70" as="geometry" />
        </mxCell>

        <!-- Almacenes de Datos D1 a D5 -->
        <mxCell id="D1" value="&lt;b&gt;D1&lt;/b&gt; | Usuarios y Perfil Clínico" style="shape=partialRectangle;top=0;bottom=0;fillColor=#FFFBEB;strokeColor=#D97706;strokeWidth=2;html=1;fontFamily=Segoe UI;fontSize=11;fontColor=#78350F;whiteSpace=wrap;" vertex="1" parent="1">
          <mxGeometry x="640" y="45" width="200" height="60" as="geometry" />
        </mxCell>
        <mxCell id="D2" value="&lt;b&gt;D2&lt;/b&gt; | Catálogo Ejercicios y Biomecánica" style="shape=partialRectangle;top=0;bottom=0;fillColor=#FFFBEB;strokeColor=#D97706;strokeWidth=2;html=1;fontFamily=Segoe UI;fontSize=11;fontColor=#78350F;whiteSpace=wrap;" vertex="1" parent="1">
          <mxGeometry x="640" y="145" width="200" height="60" as="geometry" />
        </mxCell>
        <mxCell id="D3" value="&lt;b&gt;D3&lt;/b&gt; | Cronogramas y Rutinas Activas" style="shape=partialRectangle;top=0;bottom=0;fillColor=#FFFBEB;strokeColor=#D97706;strokeWidth=2;html=1;fontFamily=Segoe UI;fontSize=11;fontColor=#78350F;whiteSpace=wrap;" vertex="1" parent="1">
          <mxGeometry x="640" y="245" width="200" height="60" as="geometry" />
        </mxCell>
        <mxCell id="D4" value="&lt;b&gt;D4&lt;/b&gt; | Bitácoras, Evaluaciones y RPE" style="shape=partialRectangle;top=0;bottom=0;fillColor=#FFFBEB;strokeColor=#D97706;strokeWidth=2;html=1;fontFamily=Segoe UI;fontSize=11;fontColor=#78350F;whiteSpace=wrap;" vertex="1" parent="1">
          <mxGeometry x="640" y="345" width="200" height="60" as="geometry" />
        </mxCell>
        <mxCell id="D5" value="&lt;b&gt;D5&lt;/b&gt; | Sesiones Agenda, Muro y Chat" style="shape=partialRectangle;top=0;bottom=0;fillColor=#FFFBEB;strokeColor=#D97706;strokeWidth=2;html=1;fontFamily=Segoe UI;fontSize=11;fontColor=#78350F;whiteSpace=wrap;" vertex="1" parent="1">
          <mxGeometry x="640" y="550" width="200" height="60" as="geometry" />
        </mxCell>

        <!-- Conexiones -->
        <mxCell id="C1" value="Registro y datos de salud" style="edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;strokeColor=#0284C7;strokeWidth=1.8;fontSize=10;fontFamily=Segoe UI;" edge="1" parent="1" source="E1_1" target="PR1">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="C2" value="Guardar perfil" style="edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;strokeColor=#059669;strokeWidth=1.8;fontSize=10;fontFamily=Segoe UI;" edge="1" parent="1" source="PR1" target="D1">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="C3" value="Petición de entrenamiento" style="edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;strokeColor=#0284C7;strokeWidth=1.8;fontSize=10;fontFamily=Segoe UI;" edge="1" parent="1" source="E1_1" target="PR2">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="C4" value="Consultar patologías" style="edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;strokeColor=#D97706;strokeWidth=1.8;fontSize=10;fontFamily=Segoe UI;" edge="1" parent="1" source="D1" target="PR2">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="C5" value="Ejercicios compatibles" style="edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;strokeColor=#D97706;strokeWidth=1.8;fontSize=10;fontFamily=Segoe UI;" edge="1" parent="1" source="D2" target="PR2">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="C6" value="Calibración con Gemini" style="edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;strokeColor=#D97706;strokeWidth=2;fontSize=10;fontFamily=Segoe UI;" edge="1" parent="1" source="PR2" target="E4_1">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="C7" value="Guardar cronograma" style="edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;strokeColor=#059669;strokeWidth=1.8;fontSize=10;fontFamily=Segoe UI;" edge="1" parent="1" source="PR2" target="D3">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="C8" value="Rutina prescrita" style="edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;strokeColor=#059669;strokeWidth=1.8;fontSize=10;fontFamily=Segoe UI;" edge="1" parent="1" source="D3" target="E1_1">
          <mxGeometry relative="1" as="geometry">
            <Array as="points">
              <mxPoint x="590" y="275" />
              <mxPoint x="590" y="270" />
            </Array>
          </mxGeometry>
        </mxCell>
        <mxCell id="C9" value="Generar menú seguro" style="edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;strokeColor=#059669;strokeWidth=1.8;fontSize=10;fontFamily=Segoe UI;" edge="1" parent="1" source="PR3" target="E1_1">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="C10" value="Registro RPE y fotos" style="edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;strokeColor=#0284C7;strokeWidth=1.8;fontSize=10;fontFamily=Segoe UI;" edge="1" parent="1" source="E1_1" target="PR4">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="C11" value="Guardar métricas" style="edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;strokeColor=#059669;strokeWidth=1.8;fontSize=10;fontFamily=Segoe UI;" edge="1" parent="1" source="PR4" target="D4">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="C12" value="Publicar anuncio / agenda" style="edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;strokeColor=#0284C7;strokeWidth=1.8;fontSize=10;fontFamily=Segoe UI;" edge="1" parent="1" source="E2_1" target="PR5">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="C13" value="Persistir sesión" style="edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;strokeColor=#059669;strokeWidth=1.8;fontSize=10;fontFamily=Segoe UI;" edge="1" parent="1" source="PR5" target="D5">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
      </root>
    """

    # Model 3: Nivel 2
    p2_xml = """
      <root>
        <mxCell id="0" />
        <mxCell id="1" parent="0" />

        <!-- Entrada -->
        <mxCell id="IN" value="&lt;b&gt;SOLICITUD DE ENTRENAMIENTO&lt;/b&gt;&lt;br&gt;(Ej: 'Solo pecho Lunes, Miércoles y Viernes')" style="whiteSpace=wrap;html=1;fillColor=#EFF6FF;strokeColor=#2563EB;strokeWidth=2;fontFamily=Segoe UI;fontSize=12;fontColor=#1E3A8A;" vertex="1" parent="1">
          <mxGeometry x="40" y="180" width="240" height="70" as="geometry" />
        </mxCell>

        <!-- Subprocesos 2.1 a 2.4 -->
        <mxCell id="S21" value="&lt;b&gt;2.1&lt;/b&gt; Validación de Dolencias&lt;br&gt;y Zonas a Proteger" style="rounded=1;whiteSpace=wrap;html=1;arcSize=18;fillColor=#F0FDF4;strokeColor=#059669;strokeWidth=2.2;fontFamily=Segoe UI;fontSize=12;fontColor=#064E3B;" vertex="1" parent="1">
          <mxGeometry x="340" y="180" width="200" height="70" as="geometry" />
        </mxCell>
        <mxCell id="S22" value="&lt;b&gt;2.2&lt;/b&gt; Selección y Filtrado&lt;br&gt;de Ejercicios (Nivel / Equipo)" style="rounded=1;whiteSpace=wrap;html=1;arcSize=18;fillColor=#F0FDF4;strokeColor=#059669;strokeWidth=2.2;fontFamily=Segoe UI;fontSize=12;fontColor=#064E3B;" vertex="1" parent="1">
          <mxGeometry x="600" y="180" width="200" height="70" as="geometry" />
        </mxCell>
        <mxCell id="S23" value="&lt;b&gt;2.3&lt;/b&gt; Distribución Semanal&lt;br&gt;y Aislamiento Muscular" style="rounded=1;whiteSpace=wrap;html=1;arcSize=18;fillColor=#F0FDF4;strokeColor=#059669;strokeWidth=2.2;fontFamily=Segoe UI;fontSize=12;fontColor=#064E3B;" vertex="1" parent="1">
          <mxGeometry x="860" y="180" width="200" height="70" as="geometry" />
        </mxCell>
        <mxCell id="S24" value="&lt;b&gt;2.4&lt;/b&gt; Monitoreo de Fatiga&lt;br&gt;y Reposo Articular (48-72h)" style="rounded=1;whiteSpace=wrap;html=1;arcSize=18;fillColor=#F0FDF4;strokeColor=#059669;strokeWidth=2.2;fontFamily=Segoe UI;fontSize=12;fontColor=#064E3B;" vertex="1" parent="1">
          <mxGeometry x="860" y="340" width="200" height="70" as="geometry" />
        </mxCell>

        <!-- Almacenes auxiliares -->
        <mxCell id="D1_2" value="&lt;b&gt;D1&lt;/b&gt; | Ficha Clínica (Alergias / Dolor)" style="shape=partialRectangle;top=0;bottom=0;fillColor=#FFFBEB;strokeColor=#D97706;strokeWidth=2;html=1;fontFamily=Segoe UI;fontSize=11;fontColor=#78350F;whiteSpace=wrap;" vertex="1" parent="1">
          <mxGeometry x="340" y="50" width="200" height="60" as="geometry" />
        </mxCell>
        <mxCell id="D2_2" value="&lt;b&gt;D2&lt;/b&gt; | Catálogo Anatómico (GIFs y Técnica)" style="shape=partialRectangle;top=0;bottom=0;fillColor=#FFFBEB;strokeColor=#D97706;strokeWidth=2;html=1;fontFamily=Segoe UI;fontSize=11;fontColor=#78350F;whiteSpace=wrap;" vertex="1" parent="1">
          <mxGeometry x="600" y="50" width="200" height="60" as="geometry" />
        </mxCell>
        <mxCell id="D3_2" value="&lt;b&gt;D3&lt;/b&gt; | Cronograma Semanal (Planes Activos)" style="shape=partialRectangle;top=0;bottom=0;fillColor=#FFFBEB;strokeColor=#D97706;strokeWidth=2;html=1;fontFamily=Segoe UI;fontSize=11;fontColor=#78350F;whiteSpace=wrap;" vertex="1" parent="1">
          <mxGeometry x="860" y="470" width="200" height="60" as="geometry" />
        </mxCell>

        <!-- Salida -->
        <mxCell id="OUT" value="&lt;b&gt;RUTINA 100% CALIBRADA&lt;/b&gt;&lt;br&gt;(Ejercicios de Pecho seguros + Días de descanso)" style="whiteSpace=wrap;html=1;fillColor=#F0FDF4;strokeColor=#059669;strokeWidth=2;fontFamily=Segoe UI;fontSize=12;fontColor=#064E3B;" vertex="1" parent="1">
          <mxGeometry x="500" y="340" width="280" height="70" as="geometry" />
        </mxCell>

        <!-- Conexiones -->
        <mxCell id="L1" value="Parámetros del usuario" style="edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;strokeColor=#2563EB;strokeWidth=2;fontSize=10;fontFamily=Segoe UI;" edge="1" parent="1" source="IN" target="S21">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="L2" value="Restricciones articulares" style="edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;strokeColor=#D97706;strokeWidth=1.8;fontSize=10;fontFamily=Segoe UI;" edge="1" parent="1" source="D1_2" target="S21">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="L3" value="Parámetros biomecánicos seguros" style="edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;strokeColor=#059669;strokeWidth=1.8;fontSize=10;fontFamily=Segoe UI;" edge="1" parent="1" source="S21" target="S22">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="L4" value="Ejercicios compatibles" style="edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;strokeColor=#D97706;strokeWidth=1.8;fontSize=10;fontFamily=Segoe UI;" edge="1" parent="1" source="D2_2" target="S22">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="L5" value="Lista de ejercicios depurada" style="edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;strokeColor=#059669;strokeWidth=1.8;fontSize=10;fontFamily=Segoe UI;" edge="1" parent="1" source="S22" target="S23">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="L6" value="Regla 3 días aislamiento" style="edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;strokeColor=#059669;strokeWidth=1.8;fontSize=10;fontFamily=Segoe UI;" edge="1" parent="1" source="S23" target="S24">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="L7" value="Persistir cronograma" style="edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;strokeColor=#059669;strokeWidth=1.8;fontSize=10;fontFamily=Segoe UI;" edge="1" parent="1" source="S24" target="D3_2">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="L8" value="Despachar al atleta" style="edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;strokeColor=#059669;strokeWidth=2;fontSize=10;fontFamily=Segoe UI;" edge="1" parent="1" source="S24" target="OUT">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
      </root>
    """

    drawio_template = """<mxfile host="app.diagrams.net" modified="2026-11-26T15:00:00.000Z" agent="Mozilla/5.0" version="24.0.0" type="device">
  <diagram id="dfd_0" name="DFD Nivel 0 - Contexto">
    <mxGraphModel dx="1200" dy="800" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="1200" pageHeight="600" math="0" shadow="0">
      {p0_xml}
    </mxGraphModel>
  </diagram>
  <diagram id="dfd_1" name="DFD Nivel 1 - Subsistemas">
    <mxGraphModel dx="1200" dy="800" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="1200" pageHeight="700" math="0" shadow="0">
      {p1_xml}
    </mxGraphModel>
  </diagram>
  <diagram id="dfd_2" name="DFD Nivel 2 - Prescripción 2.0">
    <mxGraphModel dx="1200" dy="800" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="1200" pageHeight="600" math="0" shadow="0">
      {p2_xml}
    </mxGraphModel>
  </diagram>
</mxfile>""".format(p0_xml=p0_xml.strip(), p1_xml=p1_xml.strip(), p2_xml=p2_xml.strip())

    import os
    docs_path = r"C:\AI_FITNESS_COACH_PROYECTO_COMPLETO\docs"
    out_file = os.path.join(docs_path, "DFD_OFICIAL_TESIS_UJGH.drawio")
    with open(out_file, "w", encoding="utf-8") as f:
        f.write(drawio_template)
    print("Archivo generado exitosamente:", out_file)

if __name__ == "__main__":
    build_drawio_file()

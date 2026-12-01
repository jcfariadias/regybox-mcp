from regybox_mcp.parsers import parse_boxes, parse_classes, parse_login_form, parse_wod

CLASSES = """
<div class="a_remaining">Qua, 2 Dez 2026</div>
<div class="filtro0"><div class="card a_aula">
 <div class="a_nome_aula"><a class="a_nome_aula_on" onclick="open_page('/class_info/?id=15')">Full Body Structure</a></div>
 <div class="a_hora">07:00 - 08:00</div><input class="timers" id="timer33376" type="hidden" value="73885">
 <div class="a_insc">21 de &infin;</div>
 <button onClick="confirmar(&quot;x&quot;, &quot;y&quot;, () =&gt; { book_class ('pages/classes/scripts/book_classes.php?id_aula=33376&amp;plano=0&amp;acs=a&amp;x=b'); });">RESERVAR</button>
</div></div>
<div class="filtro0"><div class="card a_aula">
 <div class="a_nome_aula">Hyrox</div><div class="a_hora">11:00 - 12:00</div>
 <input class="timers" id="timer33380" type="hidden" value="1"><div class="a_insc">14 de 30</div>
</div></div>
"""

BOOKED = """
<div class="card a_aula"><div class="a_nome_aula">Hyrox</div><div class="a_hora">11:00 - 12:00</div>
<div class="a_insc">6 de 30</div>
<button onclick="confirmar(&quot;Tem a certeza?&quot;, &quot;X&quot;, () =&gt; { cancel_class('pages/classes/scripts/cancel_class.php?id_aula=33382&amp;acs=a&amp;x=b'); });" class="color-red">CANCELAR</button></div>
"""

WOD = """
<div class="wod-group"><span class="wod-group-type">Mission</span><span class="wod-group-sub">Treino</span>
<div class="wod-card"><div class="wod-card-title">Warm-up</div>
<div class="wod-card-desc">40'' On<br>20'' Off</div></div></div>
"""


def test_classes_open_and_closed():
    a, b = parse_classes(CLASSES)
    assert (a.id_aula, a.name, a.time, a.enrolled, a.capacity, a.status) == (
        33376, "Full Body Structure", "07:00 - 08:00", 21, None, "open")
    assert a.book_path == "pages/classes/scripts/book_classes.php?id_aula=33376&plano=0&acs=a&x=b"
    assert (b.id_aula, b.capacity, b.status, b.book_path) == (33380, 30, "closed", None)
    assert "book_path" not in a.public()


def test_wod():
    g = parse_wod(WOD)[0]
    assert g["group"] == "Mission" and g["cards"][0]["title"] == "Warm-up"
    assert "40'' On" in g["cards"][0]["description"]


def test_booked_has_id_and_cancel_path():
    (a,) = parse_classes(BOOKED)
    assert (a.id_aula, a.status, a.button) == (33382, "booked", "CANCELAR")
    assert a.cancel_path.startswith("pages/classes/scripts/cancel_class.php?id_aula=33382")
    assert a.book_path is None and "cancel_path" not in a.public()


BOXES = """
<ul>
 <li class="item-content item-link lista_clubes" onclick="open_page('/login/?id_box=314&pwa=999999&lang=en&v=','f7-cover')">
  <div class="item-inner"><div class="item-title">	CrossFit Alges | Hybrid Lisboa</div>
  <span class="busca-alt" style="display:none">crossfit alges</span></div></li>
 <li class="item-content item-link lista_clubes" onclick="open_page('/login/?id_box=362&pwa=999999&lang=en&v=','f7-cover')">
  <div class="item-inner"><div class="item-title">101 Training Club</div></div></li>
</ul>
"""

LOGIN_FORM = """
<form class="ajax-submit" action="scripts/verifica_acesso.php?pwa=999999&id_box=314&v=" method="post" data-callback="verifica_acesso_fun">
 <input name="csrf_token" type="hidden" value="tok">
 <input name="id_box" type="hidden" value="314" />
 <input name="login" type="hidden" value="" />
 <input name="acs" type="hidden" value="a1" />
 <input type="text" inputmode="email" placeholder="Your e-mail" name="login0366f41" value="" />
 <input type="password" name="password0366f41" value="" />
 <input type="submit" name="but_dados" value="LOGIN" />
</form>
"""


def test_boxes():
    assert parse_boxes(BOXES) == [
        {"id": 314, "name": "CrossFit Alges | Hybrid Lisboa"},
        {"id": 362, "name": "101 Training Club"},
    ]


def test_login_form_dynamic_field_names():
    f = parse_login_form(LOGIN_FORM)
    assert f.action.startswith("scripts/verifica_acesso.php")
    assert (f.email_field, f.password_field) == ("login0366f41", "password0366f41")
    assert f.fields == {"csrf_token": "tok", "id_box": "314", "login": "", "acs": "a1"}


TWO_BUTTONS = """
<div class="card a_aula"><div class="a_nome_aula">WOD</div><div class="a_hora">18:00 - 19:00</div>
<button onclick="open_page('/info')">INFO</button>
<button onclick="book_class('pages/classes/scripts/book_classes.php?id_aula=40&amp;acs=a&amp;x=b')">RESERVAR</button></div>
"""


def test_action_button_need_not_be_first():
    (a,) = parse_classes(TWO_BUTTONS)
    assert (a.id_aula, a.status, a.button) == (40, "open", "RESERVAR")

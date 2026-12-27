//! The shared program in IRUI: a title and 60 rows of (label, button, label).
//! `gpu` or `cpu` picks the window; `tick` changes the title ten times a second.
use irui::*;
use std::time::Duration;

#[derive(Clone)]
enum Msg {
    Open(usize),
    Tick,
}

#[derive(Default)]
struct Model {
    opened: Option<usize>,
    tick: u32,
    ticking: bool,
}

struct Rows;
impl Program for Rows {
    type Model = Model;
    type Msg = Msg;

    fn update(m: &mut Model, msg: Msg) -> Task<Msg> {
        match msg {
            Msg::Open(i) => m.opened = Some(i),
            Msg::Tick => m.tick += 1,
        }
        Task::none()
    }

    fn subscription(m: &Model) -> Subscription<Msg> {
        if m.ticking {
            Subscription::every(Duration::from_millis(100), Msg::Tick)
        } else {
            Subscription::none()
        }
    }

    fn view(m: &mut Model, ui: &mut Ui<'_, Msg>) {
        ui.column(
            Style::default().padding_all(10.0).gap(4.0).grow(1.0),
            |ui| {
                ui.label(&match m.opened {
                    Some(i) => format!("opened row {i}"),
                    None => format!("tick {}", m.tick),
                });
                for i in 0..60 {
                    ui.row(Style::default().gap(6.0), |ui| {
                        ui.label(&format!("row {i}"));
                        ui.add(Button::new("open").on_press(Msg::Open(i)));
                        ui.label("ready");
                    });
                }
            },
        );
    }
}

fn main() {
    let has = |word: &str| std::env::args().any(|a| a == word);
    let model = Model {
        ticking: has("tick"),
        ..Model::default()
    };
    let size = Size::new(900.0, 700.0);
    if has("gpu") {
        run_windowed::<Rows>(model, "idle-bench", size).expect("window");
    } else {
        run_windowed_cpu::<Rows>(model, "idle-bench", size).expect("window");
    }
}

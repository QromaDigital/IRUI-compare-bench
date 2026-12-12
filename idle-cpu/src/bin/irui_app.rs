//! The shared program in IRUI: a title and 60 rows of (label, button, label),
//! presented through the softbuffer CPU window.
use irui::*;

#[derive(Clone)]
enum Msg {
    Open(usize),
}
struct Rows;
impl Program for Rows {
    type Model = Option<usize>;
    type Msg = Msg;
    fn update(m: &mut Option<usize>, msg: Msg) -> Task<Msg> {
        let Msg::Open(i) = msg;
        *m = Some(i);
        Task::none()
    }
    fn view(m: &mut Option<usize>, ui: &mut Ui<'_, Msg>) {
        ui.column(Style::default().padding_all(10.0).gap(4.0).grow(1.0), |ui| {
            ui.label(&match m {
                Some(i) => format!("opened row {i}"),
                None => "idle benchmark".to_owned(),
            });
            for i in 0..60 {
                ui.row(Style::default().gap(6.0), |ui| {
                    ui.label(&format!("row {i}"));
                    ui.add(Button::new("open").on_press(Msg::Open(i)));
                    ui.label("ready");
                });
            }
        });
    }
}

fn main() {
    run_windowed_cpu::<Rows>(None, "idle-bench", Size::new(900.0, 700.0)).expect("window");
}

//! The shared program in Iced (tiny-skia renderer, softbuffer presentation).
use iced::widget::{button, column, row, scrollable, text, Column};
use iced::{Element, Size};

#[derive(Default)]
struct Rows {
    opened: Option<usize>,
}
#[derive(Debug, Clone)]
enum Msg {
    Open(usize),
}

fn update(s: &mut Rows, msg: Msg) {
    let Msg::Open(i) = msg;
    s.opened = Some(i);
}
fn view(s: &Rows) -> Element<'_, Msg> {
    let title = text(match s.opened {
        Some(i) => format!("opened row {i}"),
        None => "idle benchmark".to_owned(),
    });
    let rows = Column::with_children((0..60).map(|i| {
        row![text(format!("row {i}")), button("open").on_press(Msg::Open(i)), text("ready")]
            .spacing(6)
            .into()
    }))
    .spacing(4);
    column![title, scrollable(rows)].spacing(4).padding(10).into()
}

fn main() -> iced::Result {
    iced::application(Rows::default, update, view)
        .title("idle-bench")
        .window_size(Size::new(900.0, 700.0))
        .run()
}
